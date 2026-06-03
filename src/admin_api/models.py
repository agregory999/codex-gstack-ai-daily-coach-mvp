"""Data models for lesson generation, validation, and publication."""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class LessonState(str, Enum):
    """Lifecycle states for a lesson artifact."""

    DRAFT = "draft"
    VALIDATED = "validated"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class SourceProvenance(BaseModel):
    """Represents one source used to create a lesson."""

    title: str
    url: str
    freshness: date


class LessonPayload(BaseModel):
    """Canonical lesson payload consumed by API and extension."""

    lesson_schema_version: str = Field(default="1")
    id: str
    state: LessonState = Field(default=LessonState.DRAFT)
    title: str
    who_for: str
    time_minutes: int = Field(ge=1, le=120)
    learning_abstract: str = Field(default="")
    steps: List[str]
    success_check: str
    distilled_points: List[str] = Field(default_factory=list)
    deep_dive_links: List[str] = Field(default_factory=list)
    source_provenance: List[SourceProvenance] = Field(default_factory=list)
    created_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class GenerateLessonRequest(BaseModel):
    """Request body for lesson generation."""

    role: str
    topic: str
    topics: List[str] = Field(default_factory=list)
    source_links: List[str] = Field(default_factory=list)
    custom_prompt: str = Field(default="")
    lesson_depth: str = Field(default="standard")
    complexity: str = Field(default="beginner")


class RegenerateLessonRequest(BaseModel):
    """Request body for regenerating an existing lesson."""

    lesson_id: str


class PublishLessonRequest(BaseModel):
    """Request body for publishing a validated lesson."""

    lesson_id: str


class RollbackLessonRequest(BaseModel):
    """Request body for rollback to a prior published lesson."""

    previous_lesson_id: str


class ManifestEntry(BaseModel):
    """Current lesson pointer used by the extension."""

    current_lesson_id: str
    lesson_schema_version: str
    updated_at_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApiMessage(BaseModel):
    """Generic API response payload."""

    message: str
    lesson_id: str | None = None
