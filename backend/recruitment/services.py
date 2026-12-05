from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import OperationalError, transaction
from django.db.models import F
from django.utils import timezone

from .models import (
    Application,
    ApplicationNote,
    ApplicationProfile,
    ApplicationSource,
    ApplicationStageHistory,
    Applicant,
    HistoryEventKind,
    HiringStage,
    Job,
    StageTransition,
    TerminalOutcome,
    TransitionKind,
)
from .schemas import ApplicationCreateSchema


DEMO_ACTOR_KEY = "demo-admin"
DEMO_ACTOR_NAME = "Demo Recruiter"
MAX_RESUME_BYTES = 5 * 1024 * 1024
MAX_PROJECT_LINKS = 20
MAX_ROLE_ANSWER_LENGTH = 4000
MIN_PHONE_DIGITS = 7
MAX_PHONE_DIGITS = 15
MAX_ROLE_ANSWER_KEYS = {
    "founding-engineer": {
        "hardest_production_problem",
        "why_should_hire",
    },
    "sales-executive": {
        "sales_experience",
        "customer_objection_example",
    },
}
FOUNDING_REQUIRED_KEYS = {
    "hardest_production_problem",
    "why_should_hire",
}


class DomainError(Exception):
    status_code = 422
    error_code = "domain_validation_error"

    def __init__(self, message: str, *, error_code: str | None = None) -> None:
        super().__init__(message)
        if error_code:
            self.error_code = error_code
        self.message = message


class StaleWorkflowError(DomainError):
    status_code = 409
    error_code = "stale_workflow_state"


class DatabaseBusyError(DomainError):
    status_code = 503
    error_code = "database_temporarily_busy"


class ResourceNotFoundError(DomainError):
    status_code = 404
    error_code = "not_found"


@dataclass(frozen=True)
class CreatedApplication:
    application: Application


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def normalize_phone(phone: str) -> str:
    value = phone.strip()
    digits = re.sub(r"\D", "", value)
    if not MIN_PHONE_DIGITS <= len(digits) <= MAX_PHONE_DIGITS:
        raise DomainError(
            "Phone must contain 7 to 15 digits after formatting is removed.",
            error_code="invalid_phone",
        )
    return f"+{digits}"


def validate_https_url(value: str, field_name: str) -> str:
    candidate = value.strip()
    parsed = urlparse(candidate)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise DomainError(
            f"{field_name} must be a valid HTTPS URL without embedded credentials.",
            error_code="invalid_url",
        )
    return candidate


def _validate_project_links(project_links: list[str]) -> list[str]:
    if len(project_links) > MAX_PROJECT_LINKS:
        raise DomainError("At most 20 project links may be submitted.", error_code="too_many_links")
    result: list[str] = []
    for link in project_links:
        if not isinstance(link, str) or not link.strip():
            raise DomainError("Project links must be non-empty HTTPS URLs.", error_code="invalid_project_link")
        result.append(validate_https_url(link, "project link"))
    return result


def _validate_role_answers(job: Job, profile: str, answers: dict[str, str]) -> dict[str, str]:
    if not isinstance(answers, dict):
        raise DomainError("role_answers must be an object.", error_code="invalid_role_answers")
    allowed = MAX_ROLE_ANSWER_KEYS.get(job.slug, set())
    unknown = sorted(set(answers) - allowed)
    if unknown:
        raise DomainError(
            f"Unknown role-answer keys: {', '.join(unknown)}.",
            error_code="unknown_role_answer_key",
        )
    normalized: dict[str, str] = {}
    for key, value in answers.items():
        if not isinstance(value, str) or not value.strip():
            raise DomainError(
                f"Role answer '{key}' must be a non-empty string.",
                error_code="invalid_role_answer",
            )
        value = value.strip()
        if len(value) > MAX_ROLE_ANSWER_LENGTH:
            raise DomainError(
                f"Role answer '{key}' is too long.", error_code="role_answer_too_long"
            )
        normalized[key] = value
    if profile == ApplicationProfile.FOUNDING_ENGINEER_FORM:
        missing = sorted(FOUNDING_REQUIRED_KEYS - normalized.keys())
        if missing:
            raise DomainError(
                f"Founding Engineer answers missing: {', '.join(missing)}.",
                error_code="missing_required_role_answer",
            )
    return normalized


def _validate_profile_and_fields(
    *, job: Job, payload: ApplicationCreateSchema, has_uploaded_file: bool
) -> tuple[str, str | None, list[str], dict[str, str]]:
    profile = payload.profile.strip().lower()
    valid_profiles = {choice.value for choice in ApplicationProfile}
    if profile not in valid_profiles:
        raise DomainError("Unknown application profile.", error_code="invalid_profile")

    if profile == ApplicationProfile.FOUNDING_ENGINEER_FORM:
        if job.slug != "founding-engineer":
            raise DomainError(
                "The Founding Engineer form profile may only target the Founding Engineer job.",
                error_code="profile_job_mismatch",
            )
        for label, value in {
            "current_city": payload.current_city,
            "experience_text": payload.experience_text,
        }.items():
            if not value or not value.strip():
                raise DomainError(
                    f"{label} is required for the Founding Engineer form.",
                    error_code="missing_required_field",
                )
        if not payload.resume_url or has_uploaded_file:
            raise DomainError(
                "The Founding Engineer form requires exactly one external HTTPS resume URL.",
                error_code="founding_resume_url_required",
            )

    project_links = _validate_project_links(payload.project_links)
    if profile == ApplicationProfile.FOUNDING_ENGINEER_FORM and not project_links:
        raise DomainError(
            "At least one project link is required for the Founding Engineer form.",
            error_code="project_links_required",
        )
    answers = _validate_role_answers(job, profile, payload.role_answers)
    return profile, payload.resume_url, project_links, answers


def _validate_uploaded_pdf(uploaded_file: Any) -> None:
    filename = str(getattr(uploaded_file, "name", ""))
    size = getattr(uploaded_file, "size", None)
    if not filename.lower().endswith(".pdf"):
        raise DomainError("Only PDF resume uploads are supported.", error_code="resume_type_invalid")
    if size is None or size <= 0 or size > MAX_RESUME_BYTES:
        raise DomainError("Resume PDF must be between 1 byte and 5 MiB.", error_code="resume_size_invalid")
    position = uploaded_file.tell() if hasattr(uploaded_file, "tell") else 0
    signature = uploaded_file.read(5)
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(position)
    if signature != b"%PDF-":
        raise DomainError(
            "The uploaded file does not have a basic PDF signature; this is not malware scanning.",
            error_code="resume_signature_invalid",
        )


def _resolve_job(payload: ApplicationCreateSchema) -> Job:
    if payload.job_id and payload.job_slug:
        try:
            job_by_id = Job.objects.get(pk=payload.job_id)
        except Job.DoesNotExist as exc:
            raise DomainError("The selected job was not found.", error_code="job_not_found") from exc
        if job_by_id.slug != payload.job_slug:
            raise DomainError("job_id and job_slug identify different jobs.", error_code="job_mismatch")
        job = job_by_id
    elif payload.job_id:
        try:
            job = Job.objects.get(pk=payload.job_id)
        except Job.DoesNotExist as exc:
            raise DomainError("The selected job was not found.", error_code="job_not_found") from exc
    elif payload.job_slug:
        try:
            job = Job.objects.get(slug=payload.job_slug)
        except Job.DoesNotExist as exc:
            raise DomainError("The selected job was not found.", error_code="job_not_found") from exc
    elif payload.profile.strip().lower() == ApplicationProfile.FOUNDING_ENGINEER_FORM:
        try:
            job = Job.objects.get(slug="founding-engineer")
        except Job.DoesNotExist as exc:
            raise DomainError("Founding Engineer job configuration is missing.", error_code="job_not_found") from exc
    else:
        raise DomainError("job_id or job_slug is required for the generic profile.", error_code="job_required")

    if not job.is_active:
        raise DomainError("Applications cannot be submitted to an inactive job.", error_code="job_inactive")
    return job


def _get_initial_stage(job: Job) -> HiringStage:
    stages = list(
        HiringStage.objects.filter(job=job, is_initial=True, is_active=True).order_by("id")
    )
    if len(stages) != 1 or stages[0].is_terminal:
        raise DomainError(
            "Job configuration must have exactly one active non-terminal initial stage.",
            error_code="invalid_initial_stage_configuration",
        )
    return stages[0]


def _get_or_update_applicant(*, full_name: str, email: str, phone: str):
    normalized_email = normalize_email(email)
    defaults = {
        "full_name": full_name.strip(),
        "email": email.strip(),
        "phone": phone.strip(),
        "phone_normalized": normalize_phone(phone),
    }
    # Django's get_or_create uses an internal savepoint around the insert and
    # retries the unique lookup when another request wins the race. Keeping the
    # operation intact avoids masking unrelated IntegrityError instances while
    # remaining safe inside the surrounding application transaction.
    applicant, created = Applicant.objects.get_or_create(
        email_normalized=normalized_email,
        defaults=defaults,
    )
    if not created:
        changed_fields: list[str] = []
        for field, value in defaults.items():
            if value and getattr(applicant, field) != value:
                setattr(applicant, field, value)
                changed_fields.append(field)
        if changed_fields:
            changed_fields.append("updated_at")
            applicant.save(update_fields=changed_fields)
    return applicant


def create_application(
    payload: ApplicationCreateSchema,
    *,
    uploaded_file: Any | None = None,
    source: str = ApplicationSource.LOCAL_API,
    submitted_at=None,
) -> CreatedApplication:
    if uploaded_file is not None:
        _validate_uploaded_pdf(uploaded_file)
    normalized_submitted_phone = normalize_phone(payload.phone)
    if payload.resume_url:
        payload.resume_url = validate_https_url(payload.resume_url, "resume_url")
    if payload.linkedin_url:
        payload.linkedin_url = validate_https_url(payload.linkedin_url, "linkedin_url")
    if uploaded_file is not None and payload.resume_url:
        raise DomainError(
            "Provide either an uploaded PDF or an external resume URL, not both.",
            error_code="resume_sources_conflict",
        )
    if uploaded_file is None and not payload.resume_url:
        raise DomainError(
            "Exactly one resume source is required.", error_code="resume_source_required"
        )

    job = _resolve_job(payload)
    profile, resume_url, project_links, answers = _validate_profile_and_fields(
        job=job, payload=payload, has_uploaded_file=uploaded_file is not None
    )
    stored_resume_name: str | None = None
    if uploaded_file is not None:
        content = uploaded_file.read()
        stored_resume_name = default_storage.save(
            f"resumes/{uuid.uuid4().hex}.pdf", ContentFile(content)
        )

    try:
        with transaction.atomic():
            initial_stage = _get_initial_stage(job)
            applicant = _get_or_update_applicant(
                full_name=payload.full_name,
                email=payload.email,
                phone=payload.phone,
            )
            application = Application(
                applicant=applicant,
                job=job,
                current_stage=initial_stage,
                submitted_at=submitted_at or timezone.now(),
                submitted_name=payload.full_name.strip(),
                submitted_email=payload.email.strip(),
                submitted_phone=payload.phone.strip(),
                submitted_phone_normalized=normalized_submitted_phone,
                current_city=(payload.current_city or "").strip(),
                experience_text=(payload.experience_text or "").strip(),
                linkedin_url=payload.linkedin_url or None,
                resume_file=stored_resume_name,
                resume_url=resume_url or None,
                cover_letter=(payload.cover_letter or "").strip(),
                project_links=project_links,
                role_answers=answers,
                profile=profile,
                source=source,
            )
            # Resume-source integrity is validated explicitly above and is also
            # enforced by the database constraint. Django's Python-side
            # constraint validator treats a FileField's FieldFile wrapper
            # differently from its persisted path, so validating that same
            # XOR here can reject a valid pending upload before INSERT.
            try:
                application.full_clean(validate_unique=False, validate_constraints=False)
            except DjangoValidationError as exc:
                raise DomainError(
                    "The application contains invalid field values.",
                    error_code="invalid_application_fields",
                ) from exc
            application.save(force_insert=True)
            ApplicationStageHistory.objects.create(
                application=application,
                to_stage=initial_stage,
                from_stage_name_snapshot="",
                to_stage_name_snapshot=initial_stage.name,
                transition_kind=HistoryEventKind.INITIAL,
                actor_key=DEMO_ACTOR_KEY,
                actor_display_name=DEMO_ACTOR_NAME,
                changed_at=application.submitted_at,
            )
    except OperationalError as exc:
        if stored_resume_name:
            default_storage.delete(stored_resume_name)
        if "locked" in str(exc).lower() or "busy" in str(exc).lower():
            raise DatabaseBusyError(
                "The database is temporarily busy; retry the submission.",
            ) from exc
        raise
    except Exception:
        if stored_resume_name:
            default_storage.delete(stored_resume_name)
        raise
    return CreatedApplication(application=application)


def _validate_transition(transition: StageTransition, application: Application) -> None:
    source = transition.from_stage
    destination = transition.to_stage
    if transition.job_id != application.job_id:
        raise DomainError("The transition belongs to a different job.", error_code="transition_job_mismatch")
    if source.job_id != application.job_id or destination.job_id != application.job_id:
        raise DomainError("Transition stages must belong to the application job.", error_code="stage_job_mismatch")
    if source.pk == destination.pk:
        raise DomainError("Self-transitions are not permitted.", error_code="self_transition")
    if not destination.is_active:
        raise DomainError("The destination stage is inactive.", error_code="destination_stage_inactive")
    kind = transition.transition_kind
    if kind == TransitionKind.FORWARD:
        if destination.sort_order <= source.sort_order:
            raise DomainError("Forward transitions must move to a later stage.", error_code="invalid_transition_kind")
        if destination.is_terminal and destination.terminal_outcome != TerminalOutcome.HIRED:
            raise DomainError("Forward transitions may only end in Hired.", error_code="invalid_transition_kind")
    elif kind == TransitionKind.BACKWARD:
        if destination.sort_order >= source.sort_order or destination.is_terminal:
            raise DomainError("Backward transitions must return to an earlier active stage.", error_code="invalid_transition_kind")
    elif kind == TransitionKind.REJECT:
        if destination.terminal_outcome != TerminalOutcome.REJECTED:
            raise DomainError("Reject transitions must target a rejected stage.", error_code="invalid_transition_kind")
    elif kind == TransitionKind.WITHDRAW:
        if destination.terminal_outcome != TerminalOutcome.WITHDRAWN:
            raise DomainError("Withdraw transitions must target a withdrawn stage.", error_code="invalid_transition_kind")
    elif kind == TransitionKind.REOPEN:
        if source.terminal_outcome not in {TerminalOutcome.REJECTED, TerminalOutcome.WITHDRAWN}:
            raise DomainError("Only rejected or withdrawn applications may reopen.", error_code="invalid_transition_kind")
        if destination.is_terminal:
            raise DomainError("Reopening must target an active non-terminal stage.", error_code="invalid_transition_kind")
    else:
        raise DomainError("Unknown transition kind.", error_code="invalid_transition_kind")


def transition_requires_reason(transition: StageTransition) -> bool:
    return transition.reason_required or transition.transition_kind in {
        TransitionKind.BACKWARD,
        TransitionKind.REJECT,
        TransitionKind.REOPEN,
        TransitionKind.WITHDRAW,
    }


def transition_application(
    application_id,
    *,
    target_stage_id,
    expected_stage_id,
    expected_stage_version: int,
    reason: str | None,
    changed_at=None,
) -> tuple[Application, ApplicationStageHistory]:
    reason = (reason or "").strip()
    try:
        with transaction.atomic():
            try:
                application = Application.objects.select_related("job", "current_stage").get(
                    pk=application_id
                )
            except Application.DoesNotExist as exc:
                raise ResourceNotFoundError(
                    "The requested application was not found."
                ) from exc
            if (
                application.current_stage_id != expected_stage_id
                or application.stage_version != expected_stage_version
            ):
                raise StaleWorkflowError(
                    "The application changed since it was loaded; refresh before retrying."
                )
            try:
                transition = StageTransition.objects.select_related(
                    "from_stage", "to_stage"
                ).get(
                    job=application.job,
                    from_stage_id=expected_stage_id,
                    to_stage_id=target_stage_id,
                    is_enabled=True,
                )
            except StageTransition.DoesNotExist as exc:
                raise DomainError(
                    "The requested stage transition is not permitted.",
                    error_code="transition_not_permitted",
                ) from exc
            _validate_transition(transition, application)
            needs_reason = transition_requires_reason(transition)
            if needs_reason and not reason:
                raise DomainError(
                    "A reason is required for this transition.", error_code="transition_reason_required"
                )
            event_time = changed_at or timezone.now()
            updated = Application.objects.filter(
                pk=application.pk,
                current_stage_id=expected_stage_id,
                stage_version=expected_stage_version,
            ).update(
                current_stage_id=target_stage_id,
                stage_version=F("stage_version") + 1,
                updated_at=event_time,
            )
            if updated != 1:
                raise StaleWorkflowError(
                    "The application changed since it was loaded; refresh before retrying."
                )
            application.refresh_from_db(fields=["current_stage", "stage_version", "updated_at"])
            history = ApplicationStageHistory.objects.create(
                application=application,
                from_stage=transition.from_stage,
                to_stage=transition.to_stage,
                from_stage_name_snapshot=transition.from_stage.name,
                to_stage_name_snapshot=transition.to_stage.name,
                transition_kind=transition.transition_kind,
                reason=reason,
                actor_key=DEMO_ACTOR_KEY,
                actor_display_name=DEMO_ACTOR_NAME,
                changed_at=event_time,
            )
    except OperationalError as exc:
        if "locked" in str(exc).lower() or "busy" in str(exc).lower():
            raise DatabaseBusyError(
                "The database is temporarily busy; retry the stage change."
            ) from exc
        raise
    return application, history


def create_note(application: Application, body: str) -> ApplicationNote:
    body = body.strip()
    if not body:
        raise DomainError("Note body cannot be empty.", error_code="note_empty")
    if len(body) > 4000:
        raise DomainError("Note body is too long.", error_code="note_too_long")
    return ApplicationNote.objects.create(
        application=application,
        body=body,
        actor_key=DEMO_ACTOR_KEY,
        actor_display_name=DEMO_ACTOR_NAME,
    )
