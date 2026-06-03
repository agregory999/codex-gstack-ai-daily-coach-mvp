"""Filesystem storage helpers for lesson artifacts and manifest pointers."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from admin_api.models import LessonPayload, ManifestEntry


class FileStore:
    """Filesystem-backed store for draft and published lessons."""

    def __init__(self, root: str = "data") -> None:
        """Initialize store paths.

        Args:
            root: Root data directory.
        """

        self.root = Path(root)
        self.drafts_dir = self.root / "drafts"
        self.published_dir = self.root / "published"
        self.history_dir = self.published_dir / "history"
        self.manifest_path = self.published_dir / "manifest.json"

        self.drafts_dir.mkdir(parents=True, exist_ok=True)
        self.history_dir.mkdir(parents=True, exist_ok=True)

    def draft_json_path(self, lesson_id: str) -> Path:
        """Return draft JSON path for a lesson.

        Args:
            lesson_id: Lesson identifier.

        Returns:
            Filesystem path to the draft JSON.
        """

        return self.drafts_dir / f"{lesson_id}.json"

    def draft_md_path(self, lesson_id: str) -> Path:
        """Return draft markdown path for a lesson.

        Args:
            lesson_id: Lesson identifier.

        Returns:
            Filesystem path to the draft markdown.
        """

        return self.drafts_dir / f"{lesson_id}.md"

    def save_draft(self, lesson: LessonPayload, markdown: str) -> None:
        """Persist draft JSON and markdown artifacts.

        Args:
            lesson: Lesson payload.
            markdown: Rendered markdown content.
        """

        self.draft_json_path(lesson.id).write_text(lesson.model_dump_json(indent=2), encoding="utf-8")
        self.draft_md_path(lesson.id).write_text(markdown, encoding="utf-8")

    def load_draft(self, lesson_id: str) -> LessonPayload:
        """Load draft payload from disk.

        Args:
            lesson_id: Lesson identifier.

        Returns:
            Parsed lesson payload.
        """

        content = self.draft_json_path(lesson_id).read_text(encoding="utf-8")
        return LessonPayload.model_validate_json(content)

    def write_manifest(self, manifest: ManifestEntry) -> None:
        """Write current manifest pointer.

        Args:
            manifest: Manifest entry.
        """

        self.manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")

    def read_manifest(self) -> ManifestEntry | None:
        """Read manifest if present.

        Returns:
            Manifest entry or None if not initialized.
        """

        if not self.manifest_path.exists():
            return None
        content = self.manifest_path.read_text(encoding="utf-8")
        return ManifestEntry.model_validate_json(content)

    def add_history(self, lesson_id: str, schema_version: str) -> None:
        """Append immutable publish event to history.

        Args:
            lesson_id: Published lesson ID.
            schema_version: Lesson schema version.
        """

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
        history_path = self.history_dir / f"{timestamp}-{lesson_id}.json"
        history_path.write_text(
            json.dumps(
                {
                    "lesson_id": lesson_id,
                    "lesson_schema_version": schema_version,
                    "published_at_utc": timestamp,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    def published_json_path(self, lesson_id: str) -> Path:
        """Return published lesson JSON path.

        Args:
            lesson_id: Lesson identifier.

        Returns:
            Published JSON path.
        """

        return self.published_dir / f"{lesson_id}.json"

    def published_md_path(self, lesson_id: str) -> Path:
        """Return published lesson markdown path.

        Args:
            lesson_id: Lesson identifier.

        Returns:
            Published markdown path.
        """

        return self.published_dir / f"{lesson_id}.md"

    def write_published_lesson(self, lesson: LessonPayload, markdown: str) -> None:
        """Write published lesson JSON and markdown artifacts.

        Args:
            lesson: Lesson payload to persist.
            markdown: Rendered lesson markdown.
        """

        self.published_json_path(lesson.id).write_text(lesson.model_dump_json(indent=2), encoding="utf-8")
        self.published_md_path(lesson.id).write_text(markdown, encoding="utf-8")
