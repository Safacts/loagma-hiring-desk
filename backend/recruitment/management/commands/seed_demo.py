from __future__ import annotations

from datetime import datetime, timedelta, timezone as dt_timezone
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.db import transaction

from recruitment.models import (
    Application,
    ApplicationNote,
    ApplicationProfile,
    ApplicationSource,
    HiringStage,
    Job,
    StageTransition,
    TerminalOutcome,
    TransitionKind,
)
from recruitment.schemas import ApplicationCreateSchema
from recruitment.services import (
    DEMO_ACTOR_KEY,
    DEMO_ACTOR_NAME,
    create_application,
    normalize_email,
    transition_application,
)


JOBS = {
    "founding-engineer": {
        "title": "Founding Engineer",
        "description": "Fictional engineering role used for local demonstration.",
        "stages": [
            ("applied", "Applied", 10, False, None),
            ("screening", "Screening", 20, False, None),
            ("take-home-assessment", "Take-home Assessment", 30, False, None),
            ("technical-call", "Technical Call", 40, False, None),
            ("offer", "Offer", 50, False, None),
            ("hired", "Hired", 60, True, TerminalOutcome.HIRED),
            ("rejected", "Rejected", 90, True, TerminalOutcome.REJECTED),
            ("withdrawn", "Withdrawn", 100, True, TerminalOutcome.WITHDRAWN),
        ],
        "transitions": [
            ("applied", "screening", TransitionKind.FORWARD, False, "Advance to screening"),
            ("screening", "take-home-assessment", TransitionKind.FORWARD, False, "Send take-home"),
            ("take-home-assessment", "technical-call", TransitionKind.FORWARD, False, "Invite to technical call"),
            ("technical-call", "offer", TransitionKind.FORWARD, False, "Prepare offer"),
            ("offer", "hired", TransitionKind.FORWARD, False, "Mark hired"),
            ("screening", "rejected", TransitionKind.REJECT, True, "Reject after screening"),
            ("technical-call", "rejected", TransitionKind.REJECT, True, "Reject after technical call"),
            ("offer", "rejected", TransitionKind.REJECT, True, "Decline offer"),
            ("applied", "withdrawn", TransitionKind.WITHDRAW, True, "Candidate withdrew"),
            ("screening", "withdrawn", TransitionKind.WITHDRAW, True, "Candidate withdrew"),
            ("rejected", "screening", TransitionKind.REOPEN, True, "Reopen for review"),
            ("technical-call", "screening", TransitionKind.BACKWARD, True, "Return to screening"),
            ("offer", "technical-call", TransitionKind.BACKWARD, True, "Return to technical review"),
        ],
    },
    "sales-executive": {
        "title": "Sales Executive",
        "description": "Fictional sales role used for local demonstration.",
        "stages": [
            ("applied", "Applied", 10, False, None),
            ("screening", "Screening", 20, False, None),
            ("sales-assessment", "Sales Assessment", 30, False, None),
            ("manager-interview", "Manager Interview", 40, False, None),
            ("offer", "Offer", 50, False, None),
            ("hired", "Hired", 60, True, TerminalOutcome.HIRED),
            ("rejected", "Rejected", 90, True, TerminalOutcome.REJECTED),
            ("withdrawn", "Withdrawn", 100, True, TerminalOutcome.WITHDRAWN),
        ],
        "transitions": [
            ("applied", "screening", TransitionKind.FORWARD, False, "Advance to screening"),
            ("screening", "sales-assessment", TransitionKind.FORWARD, False, "Send sales assessment"),
            ("sales-assessment", "manager-interview", TransitionKind.FORWARD, False, "Invite to manager interview"),
            ("manager-interview", "offer", TransitionKind.FORWARD, False, "Prepare offer"),
            ("offer", "hired", TransitionKind.FORWARD, False, "Mark hired"),
            ("screening", "rejected", TransitionKind.REJECT, True, "Reject after screening"),
            ("manager-interview", "rejected", TransitionKind.REJECT, True, "Reject after manager interview"),
            ("offer", "rejected", TransitionKind.REJECT, True, "Decline offer"),
            ("applied", "withdrawn", TransitionKind.WITHDRAW, True, "Candidate withdrew"),
            ("screening", "withdrawn", TransitionKind.WITHDRAW, True, "Candidate withdrew"),
            ("rejected", "screening", TransitionKind.REOPEN, True, "Reopen for review"),
            ("manager-interview", "sales-assessment", TransitionKind.BACKWARD, True, "Return to assessment"),
        ],
    },
}


CANDIDATES = [
    ("Aarav Menon", "aarav.menon@example.test", "+91 90000 00001", "Bengaluru"),
    ("Meera Iyer", "meera.iyer@example.test", "+91 90000 00002", "Chennai"),
    ("Kabir Shah", "kabir.shah@example.test", "+91 90000 00003", "Pune"),
    ("Nisha Rao", "nisha.rao@example.test", "+91 90000 00004", "Hyderabad"),
    ("Rohan Das", "rohan.das@example.test", "+91 90000 00005", "Kolkata"),
    ("Tara Kapoor", "tara.kapoor@example.test", "+91 90000 00006", "Mumbai"),
    ("Vikram Joshi", "vikram.joshi@example.test", "+91 90000 00007", "Delhi"),
    ("Ananya Pillai", "ananya.pillai@example.test", "+91 90000 00008", "Kochi"),
    ("Ishaan Verma", "ishaan.verma@example.test", "+91 90000 00009", "Noida"),
    ("Sana Sheikh", "sana.sheikh@example.test", "+91 90000 00010", "Jaipur"),
    ("Dev Malhotra", "dev.malhotra@example.test", "+91 90000 00011", "Gurugram"),
    ("Priya Nair", "priya.nair@example.test", "+91 90000 00012", "Bengaluru"),
    ("Neil Fernandes", "neil.fernandes@example.test", "+91 90000 00013", "Goa"),
    ("Kavya Bhat", "kavya.bhat@example.test", "+91 90000 00014", "Mysuru"),
    ("Arjun Sethi", "arjun.sethi@example.test", "+91 90000 00015", "Lucknow"),
    ("Maya Krishnan", "maya.krishnan@example.test", "+91 90000 00016", "Coimbatore"),
    ("Yash Gupta", "yash.gupta@example.test", "+91 90000 00017", "Indore"),
    ("Leela Thomas", "leela.thomas@example.test", "+91 90000 00018", "Thiruvananthapuram"),
    ("Aditya Rao", "aditya.rao@example.test", "+91 90000 00019", "Nagpur"),
    ("Riya Sen", "riya.sen@example.test", "+91 90000 00020", "Bhubaneswar"),
    ("Farhan Ali", "farhan.ali@example.test", "+91 90000 00021", "Ahmedabad"),
    ("Ira Kulkarni", "ira.kulkarni@example.test", "+91 90000 00022", "Nashik"),
    ("Manav Kapoor", "manav.kapoor@example.test", "+91 90000 00023", "Chandigarh"),
    ("Sonal Dutta", "sonal.dutta@example.test", "+91 90000 00024", "Patna"),
]


FOUNDER_PATHS = [
    ["applied"],
    ["applied", "screening"],
    ["applied", "screening", "take-home-assessment"],
    ["applied", "screening", "take-home-assessment", "technical-call"],
    ["applied", "screening", "take-home-assessment", "technical-call", "offer"],
    ["applied", "screening", "take-home-assessment", "technical-call", "offer", "hired"],
    ["applied", "screening", "rejected"],
    ["applied", "withdrawn"],
]

SALES_PATHS = [
    ["applied"],
    ["applied", "screening"],
    ["applied", "screening", "sales-assessment"],
    ["applied", "screening", "sales-assessment", "manager-interview"],
    ["applied", "screening", "sales-assessment", "manager-interview", "offer"],
    ["applied", "screening", "sales-assessment", "manager-interview", "offer", "hired"],
    ["applied", "screening", "rejected"],
    ["applied", "withdrawn"],
]


def _pdf_bytes(candidate_name: str, job_title: str) -> bytes:
    text = f"Loagma Hiring Desk - Fictional Resume - {candidate_name} - {job_title}"
    safe_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = f"BT /F1 14 Tf 72 720 Td ({safe_text}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + content + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii"))
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(output)


class Command(BaseCommand):
    help = "Create or preserve fictional Loagma hiring demo data."

    def handle(self, *args, **options):
        stages_by_job = self._ensure_configuration()
        created_count = 0
        existing_count = 0
        note_count = 0
        application_specs = self._application_specs()
        for spec in application_specs:
            job = Job.objects.get(slug=spec["job_slug"])
            submitted_at = spec["submitted_at"]
            candidate = CANDIDATES[spec["candidate_index"]]
            existing = Application.objects.filter(
                applicant__email_normalized=normalize_email(candidate[1]),
                job=job,
                submitted_at=submitted_at,
                source=ApplicationSource.SEED,
            ).first()
            if existing:
                application = existing
                existing_count += 1
            else:
                payload = ApplicationCreateSchema(
                    full_name=candidate[0],
                    email=candidate[1],
                    phone=candidate[2],
                    job_slug=spec["job_slug"],
                    profile=spec["profile"],
                    current_city=candidate[3],
                    experience_text=spec["experience_text"],
                    linkedin_url=spec["linkedin_url"],
                    resume_url=spec["resume_url"],
                    cover_letter=spec["cover_letter"],
                    project_links=spec["project_links"],
                    role_answers=spec["role_answers"],
                )
                upload = None
                if spec["resume_url"] is None:
                    upload = SimpleUploadedFile(
                        f"{spec['key']}.pdf",
                        _pdf_bytes(candidate[0], job.title),
                        content_type="application/pdf",
                    )
                application = create_application(
                    payload,
                    uploaded_file=upload,
                    source=ApplicationSource.SEED,
                    submitted_at=submitted_at,
                ).application
                created_count += 1
                self._advance_application(application, spec["path"], stages_by_job[spec["job_slug"]], submitted_at)
            if spec["note"]:
                _, created = ApplicationNote.objects.get_or_create(
                    application=application,
                    body=spec["note"],
                    defaults={
                        "actor_key": DEMO_ACTOR_KEY,
                        "actor_display_name": DEMO_ACTOR_NAME,
                    },
                )
                note_count += int(created)
        self.stdout.write(
            self.style.SUCCESS(
                f"seed_demo complete: created={created_count}, existing_preserved={existing_count}, "
                f"notes_created={note_count}, total_seed_applications={Application.objects.filter(source=ApplicationSource.SEED).count()}"
            )
        )

    def _ensure_configuration(self):
        stages_by_job = {}
        with transaction.atomic():
            for slug, definition in JOBS.items():
                job, _ = Job.objects.get_or_create(
                    slug=slug,
                    defaults={
                        "title": definition["title"],
                        "description": definition["description"],
                        "is_active": True,
                    },
                )
                stage_map = {}
                for code, name, sort_order, is_terminal, outcome in definition["stages"]:
                    stage, _ = HiringStage.objects.get_or_create(
                        job=job,
                        code=code,
                        defaults={
                            "name": name,
                            "sort_order": sort_order,
                            "is_initial": code == "applied",
                            "is_terminal": is_terminal,
                            "terminal_outcome": outcome,
                            "is_active": True,
                        },
                    )
                    stage_map[code] = stage
                for from_code, to_code, kind, reason_required, label in definition["transitions"]:
                    StageTransition.objects.get_or_create(
                        job=job,
                        from_stage=stage_map[from_code],
                        to_stage=stage_map[to_code],
                        defaults={
                            "transition_kind": kind,
                            "reason_required": reason_required,
                            "is_enabled": True,
                            "label": label,
                        },
                    )
                stages_by_job[slug] = stage_map
        return stages_by_job

    def _advance_application(self, application, path, stages_by_code, submitted_at):
        for step, code in enumerate(path[1:], start=1):
            target = stages_by_code[code]
            reason = "" if code not in {"rejected", "withdrawn"} else "Fictional seed decision for demonstration."
            application, _ = transition_application(
                application.id,
                target_stage_id=target.id,
                expected_stage_id=application.current_stage_id,
                expected_stage_version=application.stage_version,
                reason=reason,
                changed_at=submitted_at + timedelta(days=step),
            )

    def _application_specs(self):
        base = datetime(2026, 10, 1, 9, 0, tzinfo=dt_timezone.utc)
        specs = []
        for index in range(18):
            profile = (
                ApplicationProfile.FOUNDING_ENGINEER_FORM
                if index in {0, 4, 8, 12, 16}
                else ApplicationProfile.GENERIC
            )
            external = profile == ApplicationProfile.FOUNDING_ENGINEER_FORM or index % 3 == 1
            specs.append(
                self._spec(
                    key=f"founder-{index:02d}",
                    job_slug="founding-engineer",
                    candidate_index=index,
                    path=FOUNDER_PATHS[index % len(FOUNDER_PATHS)],
                    submitted_at=base + timedelta(days=index * 2),
                    profile=profile,
                    external=external,
                    index=index,
                )
            )
        specs.append(
            self._spec(
                key="founder-reapplication-aarav",
                job_slug="founding-engineer",
                candidate_index=0,
                path=["applied", "screening"],
                submitted_at=base + timedelta(days=50),
                profile=ApplicationProfile.GENERIC,
                external=True,
                index=25,
            )
        )
        sales_candidates = [0, 1, *range(18, 30)]
        for index, candidate_index in enumerate(sales_candidates):
            specs.append(
                self._spec(
                    key=f"sales-{index:02d}",
                    job_slug="sales-executive",
                    candidate_index=candidate_index % len(CANDIDATES),
                    path=SALES_PATHS[index % len(SALES_PATHS)],
                    submitted_at=base + timedelta(days=1 + index * 2),
                    profile=ApplicationProfile.GENERIC,
                    external=index % 2 == 0,
                    index=30 + index,
                )
            )
        return specs

    def _spec(self, *, key, job_slug, candidate_index, path, submitted_at, profile, external, index):
        candidate = CANDIDATES[candidate_index]
        is_founder_form = profile == ApplicationProfile.FOUNDING_ENGINEER_FORM
        is_demo_resume_candidate = candidate[0] == "Leela Thomas"
        return {
            "key": key,
            "job_slug": job_slug,
            "candidate_index": candidate_index,
            "path": path,
            "submitted_at": submitted_at,
            "profile": profile,
            "experience_text": ["2.5 years", "6 months", "1 year 8 months", "Fresher"][index % 4],
            "linkedin_url": f"https://www.linkedin.com/in/fictional-candidate-{candidate_index + 1}" if index % 3 else None,
            "resume_url": f"https://example.test/resumes/{key}.pdf" if external else None,
            "cover_letter": (
                "At a fictional logistics startup, I traced a delayed order queue to a retry loop "
                "that was amplifying one warehouse timeout. I added bounded retries, surfaced the "
                "failure in the operations view, and wrote a short runbook so the team could recover "
                "without waiting for engineering. I enjoy work where a small, clear fix improves the "
                "day-to-day experience for customers and operators."
                if is_demo_resume_candidate
                else (f"Fictional cover letter for {candidate[0]}." if index % 2 == 0 else "")
            ),
            "project_links": [
                f"https://example.test/projects/{key}-one",
                f"https://example.test/projects/{key}-two",
            ]
            if is_founder_form or is_demo_resume_candidate
            else ([f"https://example.test/projects/{key}"] if index % 4 == 0 else []),
            "role_answers": (
                {
                    "hardest_production_problem": "Reduced a fictional queue backlog by isolating slow work.",
                    "why_should_hire": "Strong ownership and clear incident communication.",
                }
                if is_founder_form
                else ({"sales_experience": "Built a fictional B2B pipeline.",} if job_slug == "sales-executive" and index % 3 == 0 else {})
            ),
            "note": f"Initial fictional recruiter review for {candidate[0]}." if index % 3 == 0 else "",
        }
