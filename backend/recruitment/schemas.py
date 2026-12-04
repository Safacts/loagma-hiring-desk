from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from ninja import Schema
from pydantic import Field, field_validator

from .models import ApplicationProfile


def _strip(value: str | None) -> str | None:
    return value.strip() if value is not None else None


class ApplicationCreateSchema(Schema):
    full_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)
    phone: str = Field(min_length=3, max_length=40)
    job_id: UUID | None = None
    job_slug: str | None = Field(default=None, max_length=120)
    profile: str = ApplicationProfile.GENERIC
    current_city: str | None = Field(default=None, max_length=160)
    experience_text: str | None = Field(default=None, max_length=120)
    linkedin_url: str | None = Field(default=None, max_length=500)
    resume_url: str | None = Field(default=None, max_length=500)
    cover_letter: str | None = Field(default=None, max_length=10000)
    project_links: list[str] = Field(default_factory=list)
    role_answers: dict[str, str] = Field(default_factory=dict)

    @field_validator(
        "full_name",
        "email",
        "phone",
        "job_slug",
        "current_city",
        "experience_text",
        "linkedin_url",
        "resume_url",
        "cover_letter",
        mode="before",
    )
    @classmethod
    def strip_strings(cls, value: Any) -> Any:
        return _strip(value) if isinstance(value, str) else value

    @field_validator("project_links", mode="before")
    @classmethod
    def normalize_project_links(cls, value: Any) -> Any:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("project_links must be a list")
        return [item.strip() if isinstance(item, str) else item for item in value]

    @field_validator("role_answers", mode="before")
    @classmethod
    def normalize_role_answers(cls, value: Any) -> Any:
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise ValueError("role_answers must be an object")
        return {
            str(key).strip(): item.strip() if isinstance(item, str) else item
            for key, item in value.items()
        }


class JobSchema(Schema):
    id: UUID
    slug: str
    title: str
    is_active: bool


class StageSchema(Schema):
    id: UUID
    code: str
    name: str
    sort_order: int
    is_initial: bool
    is_terminal: bool
    terminal_outcome: str | None
    is_active: bool


class TransitionOptionSchema(Schema):
    id: UUID
    target_stage_id: UUID
    target_stage_name: str
    transition_kind: str
    reason_required: bool
    label: str


class ApplicationListItemSchema(Schema):
    id: UUID
    submitted_name: str
    submitted_email: str
    submitted_phone: str
    job: JobSchema
    current_stage: StageSchema
    stage_version: int
    submitted_at: datetime
    profile: str
    has_uploaded_resume: bool
    has_external_resume: bool


class PaginatedApplicationsSchema(Schema):
    items: list[ApplicationListItemSchema]
    page: int
    page_size: int
    total: int
    has_next: bool
    has_previous: bool


class ApplicantSchema(Schema):
    id: UUID
    full_name: str
    email: str
    phone: str


class ResumeSchema(Schema):
    kind: str
    available: bool
    download_url: str | None = None
    external_url: str | None = None


class ApplicationDetailSchema(Schema):
    id: UUID
    applicant: ApplicantSchema
    submitted_name: str
    submitted_email: str
    submitted_phone: str
    job: JobSchema
    current_stage: StageSchema
    stage_version: int
    submitted_at: datetime
    updated_at: datetime
    profile: str
    current_city: str
    experience_text: str
    linkedin_url: str | None
    resume: ResumeSchema
    cover_letter: str
    project_links: list[str]
    role_answers: dict[str, str]
    allowed_transitions: list[TransitionOptionSchema]


class ApplicationCreatedSchema(Schema):
    id: UUID
    job: JobSchema
    current_stage: StageSchema
    stage_version: int
    profile: str


class StageChangeSchema(Schema):
    target_stage_id: UUID
    expected_stage_id: UUID
    expected_stage_version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=2000)

    @field_validator("reason", mode="before")
    @classmethod
    def strip_reason(cls, value: Any) -> Any:
        return _strip(value) if isinstance(value, str) else value


class StageChangedSchema(Schema):
    application_id: UUID
    current_stage: StageSchema
    stage_version: int
    history_id: UUID


class HistorySchema(Schema):
    id: UUID
    from_stage_id: UUID | None
    to_stage_id: UUID
    from_stage_name_snapshot: str
    to_stage_name_snapshot: str
    transition_kind: str
    reason: str
    actor_key: str
    actor_display_name: str
    changed_at: datetime


class NoteCreateSchema(Schema):
    body: str = Field(min_length=1, max_length=4000)

    @field_validator("body", mode="before")
    @classmethod
    def strip_body(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


class NoteSchema(Schema):
    id: UUID
    body: str
    actor_key: str
    actor_display_name: str
    created_at: datetime


class ActivitySchema(Schema):
    id: UUID
    activity_type: str
    occurred_at: datetime
    actor_key: str
    actor_display_name: str
    title: str
    body: str
    from_stage_name: str | None
    to_stage_name: str | None
    transition_kind: str | None
    reason: str | None
