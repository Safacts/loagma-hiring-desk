# Architecture

## Status

This is the initial architecture proposal for Milestone 01. The Django project shell and health endpoint are implemented; domain models, migrations, workflow APIs, frontend, and packaging remain intentionally deferred until review.

## System shape

The product is a modular monolith:

```text
React + TypeScript + Vite frontend
             |
             | same-origin REST /api/*
             v
Django application + Django Ninja API
             |
             | Django ORM and transaction.atomic()
             v
SQLite (native default) or PostgreSQL (Docker target)
             |
             +-- local private media storage for resume uploads
```

The public careers website is outside the system boundary. Local ingestion is a small API contract used for fictional demo data and manual evaluation; no scraping or production connector is present.

## Backend modules

- `backend/config/`: settings, URL routing, API construction, WSGI/ASGI entrypoints.
- `backend/recruitment/`: bounded context for applicants, applications, jobs, stages, history, notes, ingestion, and future domain services.
- `backend/manage.py`: Django command entrypoint.
- Future `recruitment/services/`: application ingestion and stage transition logic where transaction and invariant handling belong.
- Future `recruitment/api/`: typed Django Ninja schemas and route handlers; handlers should translate HTTP input/output and call services.

The project uses a root `pyproject.toml` so the requested `uv run ...` evaluator commands resolve from `C:\\loagma`; the Django source remains under `backend/`. This is a deliberate evaluator-oriented variation from placing the project metadata inside `backend/`.

## API boundary

Django Ninja provides typed request/response schemas and generated OpenAPI documentation. The initial endpoint is `GET /api/health`. Future endpoints will use server-side filtering and pagination, consistent error envelopes, and explicit 404/409/422 behavior.

Authentication and authorization are intentionally absent. The application uses a server-side hardcoded demonstration actor for note/history records. Documentation must never describe this as production security.

## Transaction boundary

The stage transition service will run inside one `transaction.atomic()` block:

1. Load the application and verify the expected current stage/version.
2. Verify an enabled `StageTransition` exists for the application's job.
3. Require a reason when the transition row says so.
4. Conditionally update `current_stage_id` and increment `version`.
5. Insert `ApplicationStageHistory`.
6. Commit; otherwise roll back both the current stage and history.

On PostgreSQL, `select_for_update()` may be used as an additional lock. Because SQLite does not provide equivalent row-lock behavior, the conditional version update remains the correctness check and a database-lock failure is surfaced rather than silently retried into an incorrect state.

## Database selection

Native mode defaults to SQLite at a project-local path. Docker mode supplies PostgreSQL through environment variables. The application avoids PostgreSQL-only extensions and keeps migrations in one history. Legitimate differences, including SQLite write locking and limited row-lock semantics, are documented rather than hidden.

## Resume handling

Uploaded resumes use Django-managed local media with generated safe filenames, size/type validation, and a non-public download route. External resume URLs are validated as URLs and stored without downloading or proxying arbitrary content. The two sources are mutually exclusive per application, although a future controlled replacement flow may preserve a prior value in an audit record if required.

## Frontend and evaluator serving

Development will use Vite with an `/api` proxy to Django. Evaluator mode will build static frontend assets and serve them from Django/WhiteNoise or an equivalent lightweight mechanism. API and resume routes must be excluded from client-side fallback handling. No persistent Node.js/Bun server is required in the final unified runtime.

## Runtime and operations

Docker Compose is a local convenience, not deployment. The target stack contains Django, compiled static assets, PostgreSQL, migrations, fictional seed initialization, and persistent database/media volumes. Native bootstrap uses SQLite and is cross-platform where practical. Both modes must be explicitly marked verified only after actual execution.

## Deliberate non-decisions for this milestone

- No authentication, authorization, email, background queue, cache, microservice, object storage, AI screening, scheduling, or deployment.
- No frontend implementation before the data model/API contract review.
- No formal automated test suite because the assignment excludes tests; manual functional verification remains required.
