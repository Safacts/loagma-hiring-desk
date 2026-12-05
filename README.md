# Loagma Hiring Desk

A focused local hiring administration system for the Loagma Founding Engineer take-home assignment.

> This repository is a fictional local demonstration. It is not connected to Loagma production, is not secure for public deployment, and must not receive real applicant information.

## Current status

Milestones 02–05 are implemented and manually verified on SQLite, disposable PostgreSQL 17, the local Vite development server, and the unified Django-served frontend:

- Seven approved Django domain models and migrations.
- Idempotent `seed_demo` data for Founding Engineer and Sales Executive pipelines.
- Django Ninja OpenAPI API for jobs, applications, ingestion, resumes, stage changes, history, notes, and activity.
- Atomic stage mutation with conditional `stage_version` concurrency protection.
- Local PDF resume storage and validated external HTTPS resume links.
- React/TypeScript recruiter inbox, candidate detail workspace, activity timeline, notes, stage decisions, and data-driven pipeline view.
- Recruiter-oriented responsive navigation, persistent stage feedback, mobile pipeline/inbox layouts, formatting-independent submitted-phone search, safe LinkedIn links, clamped pagination, and favicon support.
- Same-origin compiled frontend serving through Django and WhiteNoise.
- Docker Compose packaging with PostgreSQL and named persistent volumes.
- Cross-platform native bootstrap using SQLite, uv, and Bun.

No automated test suite is included because the assignment excludes it; verification is manual and command-driven.

## Prerequisites

- Python 3.12 and [uv](https://docs.astral.sh/uv/).
- Docker Desktop must be installed and running before Compose mode is used; it is not needed for native SQLite mode. If Docker reports that its API named pipe is unavailable, start Docker Desktop and retry rather than treating it as an application defect.
- Bun is required for frontend installation/build. Node.js is not used as the frontend runtime; Vite 8.4.1's build toolchain is verified with Bun 1.4.5 and Node v24.17.0 is available for compatibility.
- Bun and Docker are our implementation choices, not Loagma requirements.

## Quick start: Docker Compose (PostgreSQL)

From `C:\loagma`:

```powershell
docker compose up --build
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). API docs are at [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs).

The app waits for PostgreSQL, applies migrations, collects static assets, and runs the idempotent `seed_demo` command before starting. `postgres_data` stores PostgreSQL files and `resume_media` stores uploaded resumes. These are Docker-managed volumes, not backups. `docker compose down -v` deletes both project volumes and is destructive.

PostgreSQL is only exposed to the Compose network; the application is bound to localhost. Docker and native mode intentionally use independent databases and media directories.

Stop with `Ctrl+C`, or use `docker compose down` to remove containers while preserving volumes.

## Quick start: native SQLite

From `C:\loagma`:

```powershell
uv run bootstrap.py
```

The bootstrap checks Python/uv and Bun, installs locked Python/frontend dependencies, builds the frontend, creates `data/` and `media/` directories, applies migrations, seeds fictional data, and starts Django at [http://127.0.0.1:8000](http://127.0.0.1:8000). The default SQLite database is `data/db.sqlite3`; native resume files are under `media/resumes/`. Run `Ctrl+C` to stop. If port 8000 is already in use, set `LOAGMA_PORT=8107` (and optionally `LOAGMA_HOST`) before running the same bootstrap command.

For individual commands:

Run all commands from `C:\loagma` or another checkout root containing `pyproject.toml`:

```powershell
uv sync --locked
uv run python backend/manage.py migrate
uv run python backend/manage.py check
uv run python backend/manage.py seed_demo
uv run python backend/manage.py runserver 127.0.0.1:8000
```

The compiled frontend can be served by Django after `bun --cwd frontend run build` and `uv run python backend/manage.py collectstatic --noinput`. In development, run the backend and `bun --cwd frontend run dev -- --host 127.0.0.1` separately; Vite proxies `/api` to Django.

The seed command is non-destructive and idempotent. Running it twice creates 33 fictional applications on a fresh database and does not duplicate them or overwrite stage decisions and notes. A representative local-PDF demo candidate is Leela Thomas; the seed includes a fictional resume PDF and a longer troubleshooting-focused cover letter for that record.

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

## Recruiter workflows

1. **Applications:** search by name, email, or phone; phone searches tolerate spaces, punctuation, and country-code formatting while preserving the submitted display value; combine job/stage filters; sort by submission date; page through the server-side result set; open a candidate.
2. **Review and progression:** inspect the submission snapshot, resume source, project links, role answers, and backend-returned permitted stage actions. Stage changes require the expected stage/version and refresh on a stale 409.
3. **Context:** add append-only internal notes and review notes plus stage history in one chronological activity feed.
4. **Pipeline:** select either seeded job to see its configured stages and bounded per-stage application counts. The UI does not hardcode a universal pipeline.

Application ingestion remains an API/Swagger demonstration rather than a candidate-facing form. See `docs/api.md` for JSON and multipart examples.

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
frontend/                               React/TypeScript/Vite recruiter UI
bootstrap.py                            native SQLite setup and server launcher
Dockerfile / docker-compose.yml         local PostgreSQL execution mode
docker/entrypoint.sh                    Compose migrations/seed/startup
```

## Scope and limitations

Authentication, authorization, real email, production integration/deployment, public careers-site rebuilding, automated tests, tags, interview scheduling, AI ranking, workflow designers, and advanced analytics are intentionally excluded. The hardcoded `demo-admin` actor is only for local demonstration. Local PDF validation checks extension, size, and a basic signature; it is not malware scanning. No public media route exposes uploaded resumes. The local Compose/native servers are demonstration runtimes, not production deployment guidance.

See `REQUIREMENTS.md`, `ASSUMPTIONS.md`, `docs/data-model.md`, `docs/architecture.md`, and `docs/api.md` for the implementation boundary and rationale.
