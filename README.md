# Loagma Hiring Desk

A focused local hiring administration backend for the Loagma Founding Engineer take-home assignment.

> This repository is a fictional local demonstration. It is not connected to Loagma production, is not secure for public deployment, and must not receive real applicant information.

## Current status

Milestone 02 backend is implemented and manually verified on SQLite and disposable PostgreSQL 17:

- Seven approved Django domain models and migrations.
- Idempotent `seed_demo` data for Founding Engineer and Sales Executive pipelines.
- Django Ninja OpenAPI API for jobs, applications, ingestion, resumes, stage changes, history, notes, and activity.
- Atomic stage mutation with conditional `stage_version` concurrency protection.
- Local PDF resume storage and validated external HTTPS resume links.

The React frontend, final Docker Compose packaging, unified static serving, and native bootstrap remain the next milestone. No automated test suite is included because the assignment excludes it.

## Prerequisites

- Python 3.12 and [uv](https://docs.astral.sh/uv/).
- Docker Desktop is optional for PostgreSQL verification and is not needed for native SQLite mode.
- Bun and Node.js are frontend-milestone prerequisites; Bun 1.4.5 and Node v24.17.0 are installed on the development workstation. Bun and Docker are project implementation choices, not Loagma requirements.

## Native backend verification

Run all commands from `C:\loagma` or another checkout root containing `pyproject.toml`:

```powershell
uv sync --locked
uv run python backend/manage.py migrate
uv run python backend/manage.py check
uv run python backend/manage.py seed_demo
uv run python backend/manage.py runserver 127.0.0.1:8000
```

The default database is `data/db.sqlite3`. The seed command is non-destructive and idempotent. Running it twice creates 33 fictional applications on a fresh database and does not duplicate them or overwrite stage decisions and notes.

## API

The API is available under `/api` and has generated documentation at `/api/docs` and `/api/openapi.json`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Service health. |
| GET | `/api/jobs` | Active jobs. |
| GET | `/api/jobs/{job_id}/stages` | Active stages for a job. |
| GET | `/api/applications` | Search/filter/sort/paginate applications. |
| GET | `/api/applications/{id}` | Full application review detail and allowed transitions. |
| POST | `/api/applications` | JSON generic or Founding Engineer-profile ingestion with external resume URL. |
| POST | `/api/applications/upload` | Multipart generic ingestion with a local PDF. |
| GET | `/api/applications/{id}/resume` | Attachment download for local PDF or link metadata for external resume. |
| PATCH | `/api/applications/{id}/stage` | Validated atomic stage transition. |
| GET | `/api/applications/{id}/history` | Chronological stage history. |
| GET/POST | `/api/applications/{id}/notes` | List or append internal notes. |
| GET | `/api/applications/{id}/activity` | Unified stage/note timeline. |

Example generic JSON submission:

```json
{
  "full_name": "Fictional Candidate",
  "email": "candidate@example.test",
  "phone": "+91 90000 00000",
  "job_slug": "sales-executive",
  "profile": "generic",
  "resume_url": "https://example.test/resumes/candidate.pdf",
  "experience_text": "2.5 years",
  "project_links": [],
  "role_answers": {}
}
```

Example stage mutation:

```json
{
  "target_stage_id": "<configured-stage-uuid>",
  "expected_stage_id": "<current-stage-uuid>",
  "expected_stage_version": 1,
  "reason": null
}
```

The server supplies the actor and audit timestamp. A stale stage/version returns HTTP 409. Invalid input/business rules return a stable error envelope such as:

```json
{"error": {"code": "transition_reason_required", "message": "A reason is required for this transition."}}
```

## Demo pipelines

- **Founding Engineer:** Applied -> Screening -> Take-home Assessment -> Technical Call -> Offer -> Hired, with configured rejection, withdrawal, backward, and reopening paths.
- **Sales Executive:** Applied -> Screening -> Sales Assessment -> Manager Interview -> Offer -> Hired, with a different transition graph.

Seed records use `example.test`, fictional names, generated small PDF files, and illustrative external URLs. External URLs are not fetched and are not claimed to be accessible resumes.

## Repository layout

```text
backend/config/                         Django settings, routing, Ninja API
backend/recruitment/models.py           seven approved domain models
backend/recruitment/schemas.py          typed API contracts
backend/recruitment/services.py         ingestion and workflow business logic
backend/recruitment/api.py              HTTP handlers
backend/recruitment/management/         seed_demo command
backend/recruitment/migrations/         Django migrations
docs/                                   architecture, data model, API, progress
data/.gitkeep                           native SQLite directory marker
pyproject.toml / uv.lock                 locked Python dependencies
frontend/                               reserved for the React milestone
```

## Scope and limitations

Authentication, authorization, real email, production integration/deployment, public careers-site rebuilding, automated tests, tags, interview scheduling, AI ranking, workflow designers, and advanced analytics are intentionally excluded. The hardcoded `demo-admin` actor is only for local demonstration. Local PDF validation checks extension, size, and a basic signature; it is not malware scanning. No public media route exposes uploaded resumes.

See `REQUIREMENTS.md`, `ASSUMPTIONS.md`, `docs/data-model.md`, `docs/architecture.md`, and `docs/api.md` for the implementation boundary and rationale.
