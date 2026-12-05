from __future__ import annotations

import uuid
from pathlib import PurePath

from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class TerminalOutcome(models.TextChoices):
    HIRED = "hired", "Hired"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"


class TransitionKind(models.TextChoices):
    FORWARD = "forward", "Forward"
    BACKWARD = "backward", "Backward"
    REJECT = "reject", "Reject"
    REOPEN = "reopen", "Reopen"
    WITHDRAW = "withdraw", "Withdraw"


class ApplicationProfile(models.TextChoices):
    GENERIC = "generic", "Generic"
    FOUNDING_ENGINEER_FORM = "founding_engineer_form", "Founding Engineer form"


class ApplicationSource(models.TextChoices):
    LOCAL_API = "local_api", "Local API"
    SEED = "seed", "Demo seed"


class HistoryEventKind(models.TextChoices):
    INITIAL = "initial", "Initial placement"
    FORWARD = TransitionKind.FORWARD, "Forward"
    BACKWARD = TransitionKind.BACKWARD, "Backward"
    REJECT = TransitionKind.REJECT, "Reject"
    REOPEN = TransitionKind.REOPEN, "Reopen"
    WITHDRAW = TransitionKind.WITHDRAW, "Withdraw"


def resume_upload_to(instance: "Application", filename: str) -> str:
    suffix = PurePath(filename).suffix.lower() or ".pdf"
    return f"resumes/{uuid.uuid4().hex}{suffix}"


class Applicant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=200)
    email = models.EmailField(max_length=320)
    email_normalized = models.EmailField(max_length=320, unique=True)
    phone = models.CharField(max_length=40)
    phone_normalized = models.CharField(max_length=16)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("full_name", "id")
        indexes = [models.Index(fields=("phone_normalized",), name="applicant_phone_idx")]

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"


class Job(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("title", "id")
        indexes = [models.Index(fields=("is_active", "title"), name="job_active_title_idx")]

    def __str__(self) -> str:
        return self.title


class HiringStage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="stages")
    code = models.SlugField(max_length=80)
    name = models.CharField(max_length=120)
    sort_order = models.PositiveIntegerField()
    is_initial = models.BooleanField(default=False)
    is_terminal = models.BooleanField(default=False)
    terminal_outcome = models.CharField(
        max_length=20,
        choices=TerminalOutcome.choices,
        blank=True,
        null=True,
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("sort_order", "name", "id")
        constraints = [
            models.UniqueConstraint(fields=("job", "code"), name="stage_job_code_unique"),
            models.UniqueConstraint(
                fields=("job",),
                condition=Q(is_initial=True, is_active=True),
                name="stage_one_active_initial_per_job",
            ),
            models.CheckConstraint(
                condition=Q(is_initial=False) | Q(is_active=True),
                name="stage_initial_must_be_active",
            ),
            models.CheckConstraint(
                condition=Q(is_initial=False) | Q(is_terminal=False),
                name="stage_initial_cannot_be_terminal",
            ),
            models.CheckConstraint(
                condition=(
                    Q(is_terminal=True, terminal_outcome__isnull=False)
                    | Q(is_terminal=False, terminal_outcome__isnull=True)
                ),
                name="stage_terminal_outcome_consistent",
            ),
            models.CheckConstraint(
                condition=Q(terminal_outcome__isnull=True)
                | Q(terminal_outcome__in=TerminalOutcome.values),
                name="stage_terminal_outcome_known",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.job.title}: {self.name}"


class StageTransition(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="transitions")
    from_stage = models.ForeignKey(
        HiringStage,
        on_delete=models.PROTECT,
        related_name="outgoing_transitions",
    )
    to_stage = models.ForeignKey(
        HiringStage,
        on_delete=models.PROTECT,
        related_name="incoming_transitions",
    )
    transition_kind = models.CharField(max_length=20, choices=TransitionKind.choices)
    reason_required = models.BooleanField(default=False)
    is_enabled = models.BooleanField(default=True)
    label = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ("from_stage__sort_order", "to_stage__sort_order", "id")
        constraints = [
            models.UniqueConstraint(
                fields=("from_stage", "to_stage"), name="transition_from_to_unique"
            ),
            models.CheckConstraint(
                condition=~Q(from_stage_id=F("to_stage_id")),
                name="transition_cannot_self_loop",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.from_stage.name} -> {self.to_stage.name}"


class Application(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    applicant = models.ForeignKey(Applicant, on_delete=models.PROTECT, related_name="applications")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="applications")
    current_stage = models.ForeignKey(
        HiringStage,
        on_delete=models.PROTECT,
        related_name="current_applications",
    )
    stage_version = models.PositiveIntegerField(default=1)
    submitted_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    submitted_name = models.CharField(max_length=200)
    submitted_email = models.EmailField(max_length=320)
    submitted_phone = models.CharField(max_length=40)
    submitted_phone_normalized = models.CharField(max_length=16)
    current_city = models.CharField(max_length=160, blank=True)
    experience_text = models.CharField(max_length=120, blank=True)
    linkedin_url = models.URLField(max_length=500, blank=True, null=True)
    resume_file = models.FileField(upload_to=resume_upload_to, blank=True, null=True)
    resume_url = models.URLField(max_length=500, blank=True, null=True)
    cover_letter = models.TextField(blank=True, validators=[MaxLengthValidator(10000)])
    project_links = models.JSONField(default=list, blank=True)
    role_answers = models.JSONField(default=dict, blank=True)
    answer_schema_version = models.PositiveSmallIntegerField(default=1)
    profile = models.CharField(
        max_length=40,
        choices=ApplicationProfile.choices,
        default=ApplicationProfile.GENERIC,
    )
    source = models.CharField(
        max_length=20,
        choices=ApplicationSource.choices,
        default=ApplicationSource.LOCAL_API,
    )

    class Meta:
        ordering = ("-submitted_at", "-id")
        indexes = [
            models.Index(
                fields=("job", "current_stage", "-submitted_at"),
                name="application_list_idx",
            ),
            models.Index(fields=("-submitted_at",), name="application_submitted_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(stage_version__gte=1), name="application_stage_version_positive"
            ),
            models.CheckConstraint(
                condition=(
                    (
                        Q(resume_file__isnull=False)
                        & ~Q(resume_file="")
                        & Q(resume_url__isnull=True)
                    )
                    | (
                        (Q(resume_file__isnull=True) | Q(resume_file=""))
                        & Q(resume_url__isnull=False)
                        & ~Q(resume_url="")
                    )
                ),
                name="application_exactly_one_resume_source",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.submitted_name} - {self.job.title}"


class ApplicationStageHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        Application,
        on_delete=models.PROTECT,
        related_name="stage_history",
    )
    from_stage = models.ForeignKey(
        HiringStage,
        on_delete=models.PROTECT,
        related_name="history_from",
        blank=True,
        null=True,
    )
    to_stage = models.ForeignKey(
        HiringStage,
        on_delete=models.PROTECT,
        related_name="history_to",
    )
    from_stage_name_snapshot = models.CharField(max_length=120, blank=True)
    to_stage_name_snapshot = models.CharField(max_length=120)
    transition_kind = models.CharField(max_length=20, choices=HistoryEventKind.choices)
    reason = models.TextField(blank=True, validators=[MaxLengthValidator(2000)])
    actor_key = models.CharField(max_length=80)
    actor_display_name = models.CharField(max_length=160)
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("changed_at", "id")
        indexes = [
            models.Index(fields=("application", "changed_at"), name="history_application_idx")
        ]
        constraints = [
            models.CheckConstraint(
                condition=~Q(to_stage_name_snapshot=""), name="history_to_stage_snapshot_present"
            ),
            models.CheckConstraint(
                condition=(
                    (
                        Q(transition_kind=HistoryEventKind.INITIAL)
                        & Q(from_stage__isnull=True)
                        & Q(from_stage_name_snapshot="")
                    )
                    | (
                        ~Q(transition_kind=HistoryEventKind.INITIAL)
                        & Q(from_stage__isnull=False)
                        & ~Q(from_stage_name_snapshot="")
                    )
                ),
                name="history_initial_source_consistent",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.application_id}: {self.transition_kind}"


class ApplicationNote(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        Application,
        on_delete=models.PROTECT,
        related_name="notes",
    )
    body = models.TextField(validators=[MaxLengthValidator(4000)])
    actor_key = models.CharField(max_length=80)
    actor_display_name = models.CharField(max_length=160)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("created_at", "id")
        indexes = [models.Index(fields=("application", "created_at"), name="note_application_idx")]
        constraints = [
            models.CheckConstraint(condition=~Q(body=""), name="note_body_not_empty")
        ]

    def __str__(self) -> str:
        return f"Note for {self.application_id}"
