# Loagma Hiring Desk - Requirements

**Status:** Milestones 02–04 complete. Backend, recruiter frontend, unified local serving, Docker Compose, and native SQLite bootstrap acceptance criteria are implemented and manually verified. Final independent review, demo recording, and submission remain pending owner approval.

## Product context

Loagma is a B2B wholesale grocery delivery marketplace. The take-home is an internal hiring administration system behind an existing careers application form. This repository is a local demonstration only and must not access or modify Loagma production systems.

Official submission deadline: **07-12-2026**
Internal target: **06-12-2026**

## Authoritative application inputs

The written brief is the minimum generic contract:

- full name;
- email;
- phone;
- resume file;
- optional cover letter;
- job applied to.

The observed Founding Engineer form additionally captures:

- current city;
- free-text experience (not guaranteed numeric);
- optional LinkedIn URL;
- required Google Docs resume URL;
- one project/app link per line;
- hardest production problem answer;
- why the candidate should be hired answer.

The backend supports both through two explicit input profiles that create the same Application domain record:

- `generic`: job, name, email, phone, and exactly one resume source are required; cover letter and observed extras are optional.
- `founding_engineer_form`: Founding Engineer job, name, email, phone, city, experience text, HTTPS resume URL, at least one project link, and both stable role answers are required. LinkedIn remains optional.

Unknown role-answer keys are rejected. The public careers website is not rebuilt and no live form integration is attempted.

## Core workflows

### 1. Application discovery and review

The API supports search by submitted candidate name/email/phone, job and stage filters, submission-date sorting, bounded pagination, stable secondary ordering, application detail, resume metadata/access, city, free-text experience, LinkedIn, cover letter, project links, and role answers. Phone-like terms are matched against a normalized submitted-phone snapshot while the original phone remains unchanged for display. Out-of-range pages clamp to the last valid page. The frontend implements loading, empty, background-refresh, retry, and error states.

### 2. Hiring progression

The API exposes current stage/version, job-owned active stages, configured permitted transitions, reason requirements, atomic stage updates, 409 stale-state protection, and chronological stage history. The current stage and transition history are written in one database transaction. Two fictional jobs have distinct pipelines.

Policy: no self-transition, skip, or unconfigured movement; forward moves later in order and may end only in Hired; reject/withdraw target matching terminal outcome; configured backward/reopen paths require reasons; reopen is only from Rejected or Withdrawn to an active non-terminal stage.

### 3. Hiring context and feedback

Application-specific append-only notes include server-generated actor and timestamp. A unified activity endpoint combines notes and stage history with deterministic chronological ordering. Notes do not change `stage_version`.

### Supporting capability: local ingestion

`POST /api/applications` accepts JSON/external-resume submissions. `POST /api/applications/upload` accepts multipart generic submissions with a PDF. The service resolves/creates the Applicant by normalized email, preserves application snapshots, assigns the configured initial stage, and writes initial history atomically. It never accepts client-supplied stage, actor, version, or audit timestamps.

### 4. Local execution

The same modular monolith supports Docker Compose with PostgreSQL 17 Alpine and native SQLite. Docker uses named `postgres_data` and `resume_media` volumes and starts through migrations, `collectstatic`, and idempotent seed initialization. Native mode uses `uv run bootstrap.py`, a relative SQLite path under `data/`, and native media under `media/`. The two modes intentionally have independent runtime records and media.

## Approved domain entities

Only these seven domain entities are implemented:

1. Applicant
2. Job
3. HiringStage
4. StageTransition
5. Application
6. ApplicationStageHistory
7. ApplicationNote

No additional domain tables are required for the current scope.

## Demo configuration

- **Founding Engineer:** Applied -> Screening -> Take-home Assessment -> Technical Call -> Offer -> Hired.
- **Sales Executive:** Applied -> Screening -> Sales Assessment -> Manager Interview -> Offer -> Hired.

Both include selective rejection/withdrawal and reopening/backward paths. `seed_demo` creates 33 fictional applications, both resume-source types, repeat applications, cross-job applications, notes, and consistent stage histories. It is idempotent and non-destructive.

## Explicit exclusions

Do not build login/signup, authorization, real email delivery, production deployment/integration, a complete public careers site, a formal automated test suite, Kubernetes, Redis, Celery, Kafka, microservices, AI screening/ranking, vector databases, external object storage, interview scheduling, generic workflow designers, advanced analytics, or tag management without explicit approval. Docker is for local development/verification only.

## Technical constraints

- Backend: Python 3.12, Django 5.2 LTS-compatible release, Django Ninja, Pydantic schemas, Django ORM, migrations, uv, and `uv.lock`.
- Frontend: React 19, TypeScript strict mode, Vite 8.4.1, Tailwind CSS 4.3.5, Bun 1.4.5, TanStack Query, React Router, Lucide icons.
- Database: SQLite native fallback and PostgreSQL verification target, one migration history.
- Resume storage: local Django-managed PDF files, 5 MiB limit, generated names, basic `%PDF-` signature check, validated HTTPS external links, controlled attachment endpoint, no public media exposure, no arbitrary remote fetch.
- Architecture: modular monolith with separate React frontend and Django Ninja REST boundary.
- No authentication: all notes/history use server-generated `demo-admin` / `Demo Recruiter`.

## Acceptance criteria status

| Criterion | Status |
|---|---|
| Seven-model relational schema and migrations | Implemented; SQLite and PostgreSQL migration checks passed. |
| Two data-driven pipelines | Implemented and seeded. |
| Search/filter/sort/pagination/detail API | Implemented and manually exercised, including formatting-independent phone search and out-of-range page recovery. |
| Generic and observed-form ingestion | Implemented and manually exercised. |
| Resume source validation and controlled access | Implemented; upload/download and external-link behavior exercised. |
| Atomic stage transitions/history and stale conflict | Implemented; success, 409 stale, invalid, reason, terminal/reopen paths exercised. |
| Notes and unified activity | Implemented and manually exercised. |
| Frontend UI | Implemented; manual browser verification completed against the Vite development server. |
| Docker Compose/native bootstrap | Implemented; disposable verification and native persistence checks recorded in `docs/progress.md`. |
| Automated tests | Intentionally excluded; manual verification recorded in `docs/progress.md`. |
