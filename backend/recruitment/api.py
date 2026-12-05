from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any
from uuid import UUID

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from ninja import File, Form, Router, UploadedFile
from pydantic import ValidationError as PydanticValidationError

from .models import (
    Application,
    ApplicationNote,
    ApplicationStageHistory,
    HiringStage,
    Job,
    StageTransition,
)
from .schemas import (
    ActivitySchema,
    ApplicantSchema,
    ApplicationCreateSchema,
    ApplicationCreatedSchema,
    ApplicationDetailSchema,
    ApplicationListItemSchema,
    HistorySchema,
    JobSchema,
    NoteCreateSchema,
    NoteSchema,
    PaginatedApplicationsSchema,
    ResumeSchema,
    StageChangedSchema,
    StageChangeSchema,
    StageSchema,
    TransitionOptionSchema,
)
from .services import (
    DomainError,
    _validate_transition,
    create_application,
    create_note,
    transition_requires_reason,
    transition_application,
)


router = Router(tags=["recruitment"])


def job_payload(job: Job) -> dict[str, Any]:
    return {
        "id": job.id,
        "slug": job.slug,
        "title": job.title,
        "is_active": job.is_active,
    }


def stage_payload(stage: HiringStage) -> dict[str, Any]:
    return {
        "id": stage.id,
        "code": stage.code,
        "name": stage.name,
        "sort_order": stage.sort_order,
        "is_initial": stage.is_initial,
        "is_terminal": stage.is_terminal,
        "terminal_outcome": stage.terminal_outcome,
        "is_active": stage.is_active,
    }


def list_item_payload(application: Application) -> dict[str, Any]:
    return {
        "id": application.id,
        "submitted_name": application.submitted_name,
        "submitted_email": application.submitted_email,
        "submitted_phone": application.submitted_phone,
        "job": job_payload(application.job),
        "current_stage": stage_payload(application.current_stage),
        "stage_version": application.stage_version,
        "submitted_at": application.submitted_at,
        "profile": application.profile,
        "has_uploaded_resume": bool(application.resume_file),
        "has_external_resume": bool(application.resume_url),
    }


def resume_payload(application: Application, request) -> dict[str, Any]:
    if application.resume_file:
        return {
            "kind": "uploaded_pdf",
            "available": True,
            "download_url": f"/api/applications/{application.id}/resume",
            "external_url": None,
        }
    if application.resume_url:
        return {
            "kind": "external_link",
            "available": True,
            "download_url": None,
            "external_url": application.resume_url,
        }
    return {
        "kind": "none",
        "available": False,
        "download_url": None,
        "external_url": None,
    }


def allowed_transition_payload(application: Application) -> list[dict[str, Any]]:
    transitions = (
        StageTransition.objects.select_related("from_stage", "to_stage")
        .filter(
            job_id=application.job_id,
            from_stage_id=application.current_stage_id,
            is_enabled=True,
            to_stage__is_active=True,
        )
        .order_by("to_stage__sort_order", "to_stage__name", "id")
    )
    payload: list[dict[str, Any]] = []
    for transition in transitions:
        try:
            _validate_transition(transition, application)
        except DomainError:
            # Keep the advertised action set consistent with the exact service
            # validation used by PATCH /stage. Invalid seed/configuration rows
            # are not presented as recruiter actions.
            continue
        payload.append(
            {
                "id": transition.id,
                "target_stage_id": transition.to_stage_id,
                "target_stage_name": transition.to_stage.name,
                "transition_kind": transition.transition_kind,
                "reason_required": transition_requires_reason(transition),
                "label": transition.label,
            }
        )
    return payload


def detail_payload(application: Application, request) -> dict[str, Any]:
    return {
        "id": application.id,
        "applicant": {
            "id": application.applicant.id,
            "full_name": application.applicant.full_name,
            "email": application.applicant.email,
            "phone": application.applicant.phone,
        },
        "submitted_name": application.submitted_name,
        "submitted_email": application.submitted_email,
        "submitted_phone": application.submitted_phone,
        "job": job_payload(application.job),
        "current_stage": stage_payload(application.current_stage),
        "stage_version": application.stage_version,
        "submitted_at": application.submitted_at,
        "updated_at": application.updated_at,
        "profile": application.profile,
        "current_city": application.current_city,
        "experience_text": application.experience_text,
        "linkedin_url": application.linkedin_url,
        "resume": resume_payload(application, request),
        "cover_letter": application.cover_letter,
        "project_links": application.project_links,
        "role_answers": application.role_answers,
        "allowed_transitions": allowed_transition_payload(application),
    }


@router.get("/jobs", response=list[JobSchema], operation_id="listJobs")
def list_jobs(request):
    return [job_payload(job) for job in Job.objects.filter(is_active=True).order_by("title", "id")]


@router.get("/jobs/{job_id}/stages", response=list[StageSchema], operation_id="listJobStages")
def list_job_stages(request, job_id: UUID):
    job = get_object_or_404(Job, pk=job_id, is_active=True)
    return [stage_payload(stage) for stage in job.stages.filter(is_active=True)]


@router.get(
    "/applications",
    response=PaginatedApplicationsSchema,
    operation_id="listApplications",
)
def list_applications(
    request,
    search: str | None = None,
    job_id: UUID | None = None,
    stage_id: UUID | None = None,
    sort: str = "submitted_at_desc",
    page: int = 1,
    page_size: int = 20,
):
    if page < 1:
        raise DomainError("page must be at least 1.", error_code="invalid_pagination")
    if page_size < 1 or page_size > 100:
        raise DomainError("page_size must be between 1 and 100.", error_code="invalid_pagination")
    if sort not in {"submitted_at_desc", "submitted_at_asc"}:
        raise DomainError("sort must be submitted_at_desc or submitted_at_asc.", error_code="invalid_sort")
    queryset = Application.objects.select_related("job", "current_stage").all()
    if search and search.strip():
        term = search.strip()
        search_filter = (
            Q(submitted_name__icontains=term)
            | Q(submitted_email__icontains=term)
            | Q(submitted_phone__icontains=term)
        )
        if re.fullmatch(r"[+\d\s().-]+", term):
            phone_digits = re.sub(r"\D", "", term)
            if len(phone_digits) >= 3:
                search_filter |= Q(submitted_phone_normalized__icontains=phone_digits)
        queryset = queryset.filter(search_filter)
    if job_id:
        queryset = queryset.filter(job_id=job_id)
    if stage_id:
        queryset = queryset.filter(current_stage_id=stage_id)
    ordering = ("-submitted_at", "-id") if sort == "submitted_at_desc" else ("submitted_at", "id")
    queryset = queryset.order_by(*ordering)
    total = queryset.count()
    last_page = max(1, (total + page_size - 1) // page_size)
    page = min(page, last_page)
    start = (page - 1) * page_size
    items = list(queryset[start : start + page_size])
    return {
        "items": [list_item_payload(application) for application in items],
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_next": start + page_size < total,
        "has_previous": page > 1,
    }


def _application_or_404(application_id: UUID) -> Application:
    return get_object_or_404(
        Application.objects.select_related("applicant", "job", "current_stage"),
        pk=application_id,
    )


@router.post(
    "/applications",
    response={201: ApplicationCreatedSchema},
    operation_id="createApplicationFromJson",
)
def create_application_from_json(request, payload: ApplicationCreateSchema):
    created = create_application(payload)
    application = created.application
    application = _application_or_404(application.id)
    return 201, {
        "id": application.id,
        "job": job_payload(application.job),
        "current_stage": stage_payload(application.current_stage),
        "stage_version": application.stage_version,
        "profile": application.profile,
    }


@router.post(
    "/applications/upload",
    response={201: ApplicationCreatedSchema},
    operation_id="createApplicationWithUpload",
)
def create_application_with_upload(
    request,
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    job_id: UUID | None = Form(None),
    job_slug: str | None = Form(None),
    profile: str = Form("generic"),
    current_city: str | None = Form(None),
    experience_text: str | None = Form(None),
    linkedin_url: str | None = Form(None),
    cover_letter: str | None = Form(None),
    project_links_json: str = Form("[]"),
    role_answers_json: str = Form("{}"),
    resume_file: UploadedFile = File(...),
):
    try:
        project_links = json.loads(project_links_json)
        role_answers = json.loads(role_answers_json)
        payload = ApplicationCreateSchema(
            full_name=full_name,
            email=email,
            phone=phone,
            job_id=job_id,
            job_slug=job_slug,
            profile=profile,
            current_city=current_city,
            experience_text=experience_text,
            linkedin_url=linkedin_url,
            cover_letter=cover_letter,
            project_links=project_links,
            role_answers=role_answers,
        )
    except (json.JSONDecodeError, PydanticValidationError, ValueError) as exc:
        raise DomainError("Invalid multipart application payload.", error_code="invalid_payload") from exc
    created = create_application(payload, uploaded_file=resume_file)
    application = _application_or_404(created.application.id)
    return 201, {
        "id": application.id,
        "job": job_payload(application.job),
        "current_stage": stage_payload(application.current_stage),
        "stage_version": application.stage_version,
        "profile": application.profile,
    }


@router.get(
    "/applications/{application_id}",
    response=ApplicationDetailSchema,
    operation_id="getApplication",
)
def get_application(request, application_id: UUID):
    return detail_payload(_application_or_404(application_id), request)


@router.get("/applications/{application_id}/resume", operation_id="getApplicationResume")
def get_application_resume(request, application_id: UUID):
    application = _application_or_404(application_id)
    if application.resume_url:
        return {
            "kind": "external_link",
            "external_url": application.resume_url,
            "message": "External resume links are returned without server-side fetching.",
        }
    if not application.resume_file:
        raise DomainError("This application has no resume.", error_code="resume_not_found")
    try:
        file_handle = application.resume_file.open("rb")
    except FileNotFoundError as exc:
        raise DomainError(
            "The uploaded resume is no longer available in local storage.",
            error_code="resume_storage_missing",
        ) from exc
    response = FileResponse(
        file_handle,
        as_attachment=True,
        filename="resume.pdf",
        content_type="application/pdf",
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response


@router.patch(
    "/applications/{application_id}/stage",
    response=StageChangedSchema,
    operation_id="changeApplicationStage",
)
def change_application_stage(request, application_id: UUID, payload: StageChangeSchema):
    application, history = transition_application(
        application_id,
        target_stage_id=payload.target_stage_id,
        expected_stage_id=payload.expected_stage_id,
        expected_stage_version=payload.expected_stage_version,
        reason=payload.reason,
    )
    return {
        "application_id": application.id,
        "current_stage": stage_payload(application.current_stage),
        "stage_version": application.stage_version,
        "history_id": history.id,
    }


@router.get(
    "/applications/{application_id}/history",
    response=list[HistorySchema],
    operation_id="listApplicationHistory",
)
def list_application_history(request, application_id: UUID):
    application = _application_or_404(application_id)
    return list(application.stage_history.all())


@router.get(
    "/applications/{application_id}/notes",
    response=list[NoteSchema],
    operation_id="listApplicationNotes",
)
def list_application_notes(request, application_id: UUID):
    application = _application_or_404(application_id)
    return list(application.notes.all())


@router.post(
    "/applications/{application_id}/notes",
    response={201: NoteSchema},
    operation_id="createApplicationNote",
)
def create_application_note(request, application_id: UUID, payload: NoteCreateSchema):
    application = _application_or_404(application_id)
    return 201, create_note(application, payload.body)


@router.get(
    "/applications/{application_id}/activity",
    response=list[ActivitySchema],
    operation_id="listApplicationActivity",
)
def list_application_activity(request, application_id: UUID):
    application = _application_or_404(application_id)
    activities: list[dict[str, Any]] = []
    for event in application.stage_history.all():
        activities.append(
            {
                "id": event.id,
                "activity_type": "stage_change",
                "occurred_at": event.changed_at,
                "actor_key": event.actor_key,
                "actor_display_name": event.actor_display_name,
                "title": (
                    "Application received"
                    if event.transition_kind == "initial"
                    else f"Moved to {event.to_stage_name_snapshot}"
                ),
                "body": event.reason,
                "from_stage_name": event.from_stage_name_snapshot or None,
                "to_stage_name": event.to_stage_name_snapshot,
                "transition_kind": event.transition_kind,
                "reason": event.reason or None,
            }
        )
    for note in application.notes.all():
        activities.append(
            {
                "id": note.id,
                "activity_type": "note",
                "occurred_at": note.created_at,
                "actor_key": note.actor_key,
                "actor_display_name": note.actor_display_name,
                "title": "Internal note",
                "body": note.body,
                "from_stage_name": None,
                "to_stage_name": None,
                "transition_kind": None,
                "reason": None,
            }
        )
    activities.sort(key=lambda item: (item["occurred_at"], item["activity_type"], str(item["id"])))
    return activities
