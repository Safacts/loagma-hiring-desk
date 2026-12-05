# Architecture

## Status

Milestones 02–05 are implemented as a modular Django monolith with a React recruiter UI. The compiled frontend can be served by Django/WhiteNoise under the same origin, while Vite provides a development server with an `/api` proxy.

## System shape

```text
React + TypeScript + Vite recruiter frontend
                    |
                    | same-origin REST /api/*
                    v
Django + Django Ninja API handlers
                    |
                    | typed Pydantic schemas
                    v
Recruitment services (ingestion, workflow, notes)
                    |
                    | Django ORM and transaction.atomic()
                    v
SQLite native default or PostgreSQL verification target
                    |
                    +-- private Django local media for uploaded resumes
                    +-- WhiteNoise static assets and Django SPA fallback
                    +-- Docker Compose: app + PostgreSQL 17 Alpine + named volumes
                    +-- Native: SQLite data/ and media/ paths
```

The public careers website is outside the boundary. Local ingestion is a small API contract used for fictional data and manual evaluation; no scraping, production connector, or external resume fetcher exists.

## Backend modules

- `backend/config/`: settings, environment-based database selection, URL routing, Ninja API construction, WSGI/ASGI entrypoints.
- `backend/recruitment/models.py`: seven approved persistence entities, TextChoices, indexes, foreign keys, and portable checks.
- `backend/recruitment/schemas.py`: typed request/response contracts and bounded input normalization.
- `backend/recruitment/services.py`: Applicant resolution, profile validation, resume persistence, initial placement, transition validation, optimistic concurrency, atomic history, and notes.
- `backend/recruitment/api.py`: HTTP handlers for jobs, applications, resumes, transitions, history, notes, and activity. Handlers do not accept authoritative actor/stage/version values beyond expected concurrency state.
- `backend/recruitment/management/commands/seed_demo.py`: validated, idempotent configuration and fictional application seeding.
- `backend/recruitment/migrations/`: one Django migration history shared by SQLite and PostgreSQL.
- `frontend/src/lib/api.ts`: one typed relative-URL client with structured error parsing and abort signals.
- `frontend/src/features/applications/`: server-filtered inbox and candidate detail workspace.
- `frontend/src/features/pipeline/`: per-stage bounded queries driven by the selected job's actual configuration.
- `frontend/src/components/`: application shell, state panels, and stage badges.
- `backend/config/frontend.py`: compiled SPA shell fallback that excludes API, admin, static, media, and asset paths.

The code deliberately avoids a repository layer, generic workflow engine, event bus, authentication subsystem, or microservice split.

## API boundary

Django Ninja generates OpenAPI at `/api/openapi.json` and Swagger UI at `/api/docs`. Stable service errors use `{error: {code, message}}` with 422 for invalid/business input, 404 for missing resources, 409 for stale workflow state, and 503 for known SQLite lock/busy contention. Pydantic/Ninja handles malformed typed request bodies.

The main read path uses `select_related` for job, current stage, and applicant detail data. Applications use portable `icontains` search across submitted name/email and raw phone, plus a normalized submitted-phone snapshot for phone-like queries. The raw phone remains the display/history value; normalized search does not consult the applicant's mutable current phone. No arbitrary substring B-tree optimization is claimed. Pagination is bounded to 100 records per page, clamps out-of-range pages to the last valid page, and is ordered by submission timestamp plus UUID.

## Domain boundaries and invariants

`Applicant` is likely identity; `Application` is a submission event with immutable snapshots. `Job` owns `HiringStage` and `StageTransition` configuration. Ordinary foreign keys preserve referential integrity but cannot compare the owner of two related stages with the transition/application job, so service validation enforces cross-job ownership. Phone normalization is deliberately bounded to 7-15 digits after formatting removal; it is not a claim of full international numbering validation.

Each application must have exactly one resume source. The service validates source count, HTTPS URLs, PDF extension/size/signature, profile requirements, and role-answer keys. The database check also covers the verified FileField empty-string/NULL representation. Uploaded files are written before the database transaction and removed on any persistence error; abrupt process termination may still leave an orphan.

## Ingestion transaction

`create_application`:

1. validates PDF, URLs, resume-source exclusivity, job/profile fields, project links, and role answers;
2. writes a uniquely named local PDF if an upload is supplied;
3. enters `transaction.atomic()`;
4. verifies the active job has exactly one active non-terminal initial stage;
5. resolves or creates the normalized-email Applicant;
6. creates the Application with submitted snapshots and server-selected initial stage;
7. inserts the initial history snapshot;
8. commits, or removes the newly written file when persistence fails.

The client cannot choose current stage, stage version, actor, or audit timestamp. Seed code may provide deterministic fictional submission timestamps explicitly.

## Stage transition transaction and concurrency

`transition_application` runs in one `transaction.atomic()` block:

1. load application and compare expected current stage/version;
2. find an enabled transition for the application's job and expected source stage;
3. validate stage ownership, destination activity, transition kind/outcome/direction, and required reason;
4. conditionally update `current_stage_id` and increment `stage_version` only when both expected values still match;
5. insert history using source/destination stage-name snapshots;
6. commit both or roll back both.

A stale expected stage/version returns HTTP 409 and no history. Notes do not increment the stage version. SQLite does not provide PostgreSQL row-lock equivalence; a lock/busy `OperationalError` is returned as a recoverable 503 rather than misreported as a conflict. The conditional update is the correctness guard on both databases.

## Resume handling

Django local storage writes `media/resumes/<uuid>.<suffix>`; the service only accepts PDF, max 5 MiB, and a basic `%PDF-` signature. That signature check is not malware scanning. Resume paths are never returned to clients. The controlled resume endpoint returns an attachment with `application/pdf` and `X-Content-Type-Options: nosniff`. External HTTPS links are returned as metadata and never fetched by the server. There is no public `MEDIA_ROOT` route.

## Database selection

Without `DATABASE_URL`, settings use `data/db.sqlite3`. A `postgres://` or `postgresql://` URL selects Django's PostgreSQL backend through `psycopg`. The same migrations were applied to SQLite and a disposable PostgreSQL 17 Alpine container. PostgreSQL provides stronger concurrent locking; SQLite's coarser write locking is a documented local limitation. The model uses no PostgreSQL-only extension or type.

## Seed and demo configuration

The management command creates two jobs, sixteen stages, twenty-five selective transitions, thirty-three applications, stage histories, and notes. It preserves existing seed records on rerun by stable fictional email/job/submission/source identity. It does not reset workflow decisions or delete manual data.

## Frontend and evaluator boundary

The frontend uses relative `/api` requests. Vite development mode proxies `/api` to `127.0.0.1:8000`; its production base is `/static/`. Candidate detail renders only backend-returned transition options, expected stage/version values, and structured errors. On HTTP 409 it invalidates detail/activity queries without blindly retrying the decision, while retaining an accessible conflict message until dismissal, a new action, or navigation to another application. Client queries do not retry known permanent 400/404/409/422 responses.

For evaluator mode, `frontend/dist` is copied into the application image or built natively. `collectstatic` places the hashed assets under `STATIC_ROOT`; WhiteNoise serves them. The Django fallback returns `index.html` only for extensionless non-API paths. Missing API paths return a JSON 404 and missing assets/media do not receive the SPA shell. Resume access remains the controlled application endpoint.

## Local execution modes

`docker compose up --build` runs an app container plus PostgreSQL 17 Alpine. Docker Desktop must be installed and running before the command is used. The app waits for database readiness, runs migrations, collects static files, seeds idempotently, and starts Django on the localhost-bound port. `postgres_data` and `resume_media` are independent named volumes; `docker compose down -v` deletes them. The Dockerfile normalizes the copied shell entrypoint to LF so a Windows checkout does not break the Linux shebang; `.gitattributes` reinforces LF for shell/container files.

`uv run bootstrap.py` runs the same migrations/seed/frontend build path against native SQLite. It discovers the Bun executable, including the standard Windows user install path when that directory is not on `PATH`. Native and Docker data are intentionally not synchronized.

Neither local mode is a production deployment recommendation: there is no authentication/authorization, no real applicant data boundary, and no backup system.
