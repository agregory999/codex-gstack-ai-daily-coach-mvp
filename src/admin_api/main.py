"""FastAPI application for lesson admin workflows."""

from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import PlainTextResponse

from admin_api.config import Settings, get_settings
from admin_api.models import (
    ApiMessage,
    GenerateLessonRequest,
    LessonPayload,
    ManifestEntry,
    PublishLessonRequest,
    RegenerateLessonRequest,
    RollbackLessonRequest,
)
from admin_api.service import LessonService
from admin_api.store import FileStore

app = FastAPI(title="AI Daily Coach Admin API", version="0.1.0")


def _service(settings: Settings) -> LessonService:
    """Build service instance from settings.

    Args:
        settings: Runtime settings.

    Returns:
        Lesson service object.
    """

    return LessonService(
        store=FileStore(root=settings.data_root),
        oci_upload_enabled=settings.oci_upload_enabled,
        oci_profile=settings.oci_profile,
        oci_namespace=settings.oci_namespace,
        oci_bucket=settings.oci_bucket,
        oci_published_prefix=settings.oci_published_prefix,
    )


def require_admin_token(
    x_admin_token: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> None:
    """Validate shared bearer token for admin endpoints.

    Args:
        x_admin_token: Incoming admin token header.
        settings: Runtime settings.

    Raises:
        HTTPException: If token does not match configured token.
    """

    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health", response_model=ApiMessage)
def health() -> ApiMessage:
    """Return basic health status.

    Returns:
        Success heartbeat message.
    """

    return ApiMessage(message="ok")


@app.post("/admin/lesson/generate", response_model=LessonPayload, dependencies=[Depends(require_admin_token)])
def generate_lesson(request: GenerateLessonRequest, settings: Settings = Depends(get_settings)) -> LessonPayload:
    """Generate a draft lesson artifact.

    Args:
        request: Lesson generation request.
        settings: Runtime settings.

    Returns:
        Generated lesson payload.
    """

    return _service(settings).generate(
        role=request.role,
        topic=request.topic,
        complexity=request.complexity,
        topics=request.topics,
        source_links=request.source_links,
        custom_prompt=request.custom_prompt,
        lesson_depth=request.lesson_depth,
    )


@app.post("/admin/lesson/validate", response_model=LessonPayload, dependencies=[Depends(require_admin_token)])
def validate_lesson(request: PublishLessonRequest, settings: Settings = Depends(get_settings)) -> LessonPayload:
    """Validate a draft lesson and move it to validated state.

    Args:
        request: Lesson validation request.
        settings: Runtime settings.

    Returns:
        Validated lesson payload.
    """

    try:
        return _service(settings).validate(lesson_id=request.lesson_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Lesson not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/admin/lesson/publish", response_model=ManifestEntry, dependencies=[Depends(require_admin_token)])
def publish_lesson(request: PublishLessonRequest, settings: Settings = Depends(get_settings)) -> ManifestEntry:
    """Publish a validated lesson and update manifest pointer.

    Args:
        request: Publish request.
        settings: Runtime settings.

    Returns:
        Updated manifest entry.
    """

    try:
        return _service(settings).publish(lesson_id=request.lesson_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Lesson not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/admin/lesson/rollback", response_model=ManifestEntry, dependencies=[Depends(require_admin_token)])
def rollback_lesson(request: RollbackLessonRequest, settings: Settings = Depends(get_settings)) -> ManifestEntry:
    """Rollback manifest pointer to a prior lesson.

    Args:
        request: Rollback request.
        settings: Runtime settings.

    Returns:
        Updated manifest entry.
    """

    try:
        return _service(settings).rollback(lesson_id=request.previous_lesson_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Lesson not found") from exc


@app.post("/admin/lesson/regenerate", response_model=LessonPayload, dependencies=[Depends(require_admin_token)])
def regenerate_lesson(request: RegenerateLessonRequest, settings: Settings = Depends(get_settings)) -> LessonPayload:
    """Regenerate lesson content from existing lesson context.

    Args:
        request: Regeneration request payload.
        settings: Runtime settings.

    Returns:
        New draft lesson payload.
    """

    try:
        existing = _service(settings).store.load_draft(lesson_id=request.lesson_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Lesson not found") from exc

    return _service(settings).generate(
        role=existing.who_for,
        topic=existing.title.replace("Lesson of the Day: ", ""),
        complexity="intermediate",
        source_links=existing.deep_dive_links,
        custom_prompt=existing.learning_abstract,
        lesson_depth="deep",
    )


@app.get("/lesson/current", response_model=ManifestEntry)
def current_manifest(settings: Settings = Depends(get_settings)) -> ManifestEntry:
    """Get current manifest pointer for extension consumption.

    Args:
        settings: Runtime settings.

    Returns:
        Current manifest entry.
    """

    manifest = _service(settings).store.read_manifest()
    if manifest is None:
        raise HTTPException(status_code=404, detail="Manifest not initialized")
    return manifest


@app.get("/lesson/current/payload", response_model=LessonPayload)
def current_lesson_payload(settings: Settings = Depends(get_settings)) -> LessonPayload:
    """Get current published lesson payload for extension display.

    Args:
        settings: Runtime settings.

    Returns:
        Current lesson payload.
    """

    service = _service(settings)
    manifest = service.store.read_manifest()
    if manifest is None:
        raise HTTPException(status_code=404, detail="Manifest not initialized")

    try:
        return service.store.load_draft(lesson_id=manifest.current_lesson_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Published lesson payload not found") from exc


@app.get("/lesson/current/markdown", response_class=PlainTextResponse)
def current_lesson_markdown(settings: Settings = Depends(get_settings)) -> str:
    """Get current published lesson markdown for extension and debugging.

    Args:
        settings: Runtime settings.

    Returns:
        Current lesson markdown.
    """

    service = _service(settings)
    manifest = service.store.read_manifest()
    if manifest is None:
        raise HTTPException(status_code=404, detail="Manifest not initialized")

    path = service.store.draft_md_path(manifest.current_lesson_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Published lesson markdown not found")
    return path.read_text(encoding="utf-8")
