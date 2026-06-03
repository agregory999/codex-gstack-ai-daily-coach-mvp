"""Service layer for generation, validation, publish, and rollback."""

from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from admin_api.models import LessonPayload, LessonState, ManifestEntry
from admin_api.oci_publish import upload_file_with_oci_cli
from admin_api.store import FileStore
from lesson_generator.generator import generate_lesson_payload, render_lesson_markdown


class LessonService:
    """Coordinates lesson lifecycle workflows."""

    def __init__(
        self,
        store: FileStore,
        *,
        oci_upload_enabled: bool = False,
        oci_profile: str = "",
        oci_namespace: str = "",
        oci_bucket: str = "",
        oci_published_prefix: str = "published",
    ) -> None:
        """Initialize service dependencies.

        Args:
            store: Backing artifact store.
            oci_upload_enabled: Whether OCI upload is enabled for publish operations.
            oci_profile: OCI CLI profile to use for uploads.
            oci_namespace: OCI namespace for object storage.
            oci_bucket: OCI bucket name.
            oci_published_prefix: Prefix used for published artifacts.
        """

        self.store = store
        self.oci_upload_enabled = oci_upload_enabled
        self.oci_profile = oci_profile
        self.oci_namespace = oci_namespace
        self.oci_bucket = oci_bucket
        self.oci_published_prefix = oci_published_prefix.strip("/")

    def generate(
        self,
        role: str,
        topic: str,
        complexity: str,
        *,
        topics: list[str] | None = None,
        source_links: list[str] | None = None,
        custom_prompt: str = "",
        lesson_depth: str = "standard",
    ) -> LessonPayload:
        """Generate and persist a draft lesson.

        Args:
            role: Target role.
            topic: Lesson topic.
            complexity: Complexity level.
            topics: Optional sub-topic list.
            source_links: Optional source links for richer lesson generation.
            custom_prompt: Optional user-authored generation objective.
            lesson_depth: Requested lesson depth.

        Returns:
            Draft lesson payload.
        """

        lesson = generate_lesson_payload(
            role=role,
            topic=topic,
            complexity=complexity,
            topics=topics,
            source_links=source_links,
            custom_prompt=custom_prompt,
            lesson_depth=lesson_depth,
        )
        markdown = render_lesson_markdown(lesson)
        self.store.save_draft(lesson=lesson, markdown=markdown)
        return lesson

    def validate(self, lesson_id: str) -> LessonPayload:
        """Validate lesson schema and transition to validated state.

        Args:
            lesson_id: Lesson identifier.

        Returns:
            Validated lesson payload.
        """

        lesson = self.store.load_draft(lesson_id=lesson_id)
        if lesson.lesson_schema_version != "1":
            raise ValueError(f"Unsupported lesson schema version: {lesson.lesson_schema_version}")
        self._validate_quality_guardrails(lesson=lesson)
        lesson.state = LessonState.VALIDATED
        markdown = render_lesson_markdown(lesson)
        self.store.save_draft(lesson=lesson, markdown=markdown)
        return lesson

    def publish(self, lesson_id: str) -> ManifestEntry:
        """Publish a validated lesson and update manifest pointer.

        Args:
            lesson_id: Lesson identifier.

        Returns:
            Updated manifest entry.
        """

        lesson = self.store.load_draft(lesson_id=lesson_id)
        if lesson.state != LessonState.VALIDATED:
            raise ValueError("Lesson must be validated before publish.")

        lesson.state = LessonState.PUBLISHED
        markdown = render_lesson_markdown(lesson)
        self.store.save_draft(lesson=lesson, markdown=markdown)
        self.store.write_published_lesson(lesson=lesson, markdown=markdown)

        manifest = ManifestEntry(
            current_lesson_id=lesson.id,
            lesson_schema_version=lesson.lesson_schema_version,
            updated_at_utc=datetime.now(timezone.utc),
        )
        self.store.write_manifest(manifest=manifest)
        self.store.add_history(lesson_id=lesson.id, schema_version=lesson.lesson_schema_version)
        self._upload_published_artifacts(lesson_id=lesson.id)
        return manifest

    def rollback(self, lesson_id: str) -> ManifestEntry:
        """Rollback manifest pointer to a prior lesson ID.

        Args:
            lesson_id: Prior lesson ID to restore.

        Returns:
            Updated manifest entry.
        """

        lesson = self.store.load_draft(lesson_id=lesson_id)
        manifest = ManifestEntry(
            current_lesson_id=lesson.id,
            lesson_schema_version=lesson.lesson_schema_version,
            updated_at_utc=datetime.now(timezone.utc),
        )
        self.store.write_manifest(manifest=manifest)
        self.store.add_history(lesson_id=lesson.id, schema_version=lesson.lesson_schema_version)
        self._upload_manifest_only()
        return manifest

    def _validate_quality_guardrails(self, lesson: LessonPayload) -> None:
        """Run guardrail checks before allowing a lesson to be validated.

        Args:
            lesson: Lesson payload to validate.

        Raises:
            ValueError: If any guardrail check fails.
        """

        normalized_steps = [step.strip().lower() for step in lesson.steps]
        if len(set(normalized_steps)) != len(normalized_steps):
            raise ValueError("Validation failed: duplicate lesson steps detected.")
        if lesson.time_minutes < 15:
            raise ValueError("Validation failed: lesson is too short for daily learning target.")

        urls = list(lesson.deep_dive_links) + [item.url for item in lesson.source_provenance]
        for url in urls:
            self._validate_url_syntax(url=url)

        if os.getenv("VALIDATE_REMOTE_LINKS", "false").lower() == "true":
            for url in urls:
                self._validate_url_reachable(url=url)

    def _validate_url_syntax(self, url: str) -> None:
        """Validate URL shape used in lessons.

        Args:
            url: URL string to validate.

        Raises:
            ValueError: If URL is malformed.
        """

        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"Validation failed: malformed URL detected ({url}).")

    def _validate_url_reachable(self, url: str) -> None:
        """Validate URL reachability with a short HEAD request.

        Args:
            url: URL string to validate.

        Raises:
            ValueError: If URL cannot be reached successfully.
        """

        request = Request(url=url, method="HEAD")
        try:
            with urlopen(request, timeout=3) as response:  # nosec B310
                status = getattr(response, "status", 200)
            if status >= 400:
                raise ValueError(f"Validation failed: URL returned HTTP {status} ({url}).")
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Validation failed: URL unreachable ({url}).") from exc

    def _upload_published_artifacts(self, lesson_id: str) -> None:
        """Upload published lesson artifacts and manifest to OCI when enabled.

        Args:
            lesson_id: Lesson identifier being published.
        """

        if not self.oci_upload_enabled:
            return

        targets: list[tuple[str, Path]] = [
            (f"{self.oci_published_prefix}/{lesson_id}.json", self.store.published_json_path(lesson_id)),
            (f"{self.oci_published_prefix}/{lesson_id}.md", self.store.published_md_path(lesson_id)),
            (f"{self.oci_published_prefix}/manifest.json", self.store.manifest_path),
        ]

        for object_name, file_path in targets:
            upload_file_with_oci_cli(
                profile=self.oci_profile,
                namespace=self.oci_namespace,
                bucket=self.oci_bucket,
                object_name=object_name,
                file_path=file_path,
            )

    def _upload_manifest_only(self) -> None:
        """Upload only manifest pointer for rollback operations."""

        if not self.oci_upload_enabled:
            return

        upload_file_with_oci_cli(
            profile=self.oci_profile,
            namespace=self.oci_namespace,
            bucket=self.oci_bucket,
            object_name=f"{self.oci_published_prefix}/manifest.json",
            file_path=self.store.manifest_path,
        )
