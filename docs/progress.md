# Implementation Progress

## Milestone 01 - project initialization and architecture review

**Status:** Complete and merged to `main` before Milestone 02.

- Created `C:\loagma`, isolated worktrees, project documentation, root `pyproject.toml`, `.python-version`, `uv.lock`, and minimal Django/Django Ninja health API.
- Recorded the written-brief versus observed Founding Engineer form discrepancy.
- Installed and verified Bun 1.4.5, Node v24.17.0, Vite 8.4.1 smoke, Docker Desktop CLI 4.101.0, Docker Engine 29.10.1, and Docker Compose v5.8.1.
- Created and pushed the authorized public repository `https://github.com/Safacts/loagma-hiring-desk`.
- Approved schema corrections were carried into Milestone 02 rather than silently changing them.

## Milestone 02 - approved complete backend

**Status:** Implemented and manually verified in isolated worktree `C:\loagma-dex-m02-backend` on branch `feat/milestone-02-backend`. Frontend and packaging remain deferred.

### Implemented

- Seven approved UUID domain models: Applicant, Job, HiringStage, StageTransition, Application, ApplicationStageHistory, ApplicationNote.
- PostgreSQL/SQLite-compatible migrations `0001_initial` and `0002` for the corrected FileField resume-source check.
- Conditional unique active initial-stage constraint plus terminal/initial, outcome, self-loop, stage-version, history-snapshot, and non-empty-note checks.
- `stage_version` optimistic concurrency semantics and atomic stage-history insertion.
- Generic and Founding Engineer input profiles with explicit role-answer keys, bounded free-text `experience_text`, HTTPS URL validation, and unknown-key rejection.
- 5 MiB PDF upload validation with extension, size, basic `%PDF-` signature, generated storage path, controlled attachment download, and failure cleanup.
- External HTTPS resume links without server-side fetching.
- Jobs/stages/application discovery/detail/ingestion/resume/stage/history/notes/activity APIs.
- Idempotent `seed_demo` with two different pipelines, 33 fictional applications, 104 history records, 11 notes, 16 local PDFs, and 17 external resume links on a fresh database.
- `docs/api.md` for frontend integration.

### Actual verification evidence

SQLite from the isolated worktree:

- `python -m uv sync --locked` passed (the current shell exposes uv via `python -m uv`; normal evaluator command remains `uv`).
- `manage.py check`, `compileall`, `migrate --noinput`, and `makemigrations --check --dry-run` passed.
- `seed_demo` twice: first `created=33, notes_created=11`; second `created=0, existing_preserved=33, notes_created=0`.
- Final seeded counts: 24 Applicants, 2 Jobs, 16 HiringStages, 25 StageTransitions, 33 Applications, 104 ApplicationStageHistory records, 11 ApplicationNotes.
- HTTP 200 verified for health, OpenAPI, docs, jobs, stages, list, detail, history, and activity.
- Search/filter/pagination and combined candidate/job filtering returned expected matching totals.
- JSON generic ingestion returned 201; Founding profile missing answer, unknown role key, missing resume, and HTTP resume URL returned 422.
- Multipart local PDF ingestion returned 201. Resume download returned 200, `application/pdf`, attachment filename `resume.pdf`, `X-Content-Type-Options: nosniff`, and 643-byte response for a seeded fictional PDF. External resume endpoint returned link metadata without fetching.
- Note creation returned 201; blank note returned 422.
- Valid stage transition returned 200 and incremented version; stale request returned 409; missing rejection reason returned 422; cross-job target and unconfigured terminal bypass returned 422; configured rejection and reopening both returned 200; temporarily disabling a transition produced 422 and was restored.
- Direct database checks rejected duplicate active initial stage, terminal initial stage, zero stage version, no resume source, and both resume sources.
- Reapplication verification reused one Applicant, created two Applications for the same job, preserved the first application's snapshots, and updated only current Applicant display values.
- Forced history insertion failure proved stage, version, and history rolled back together.
- Restarted the local server and re-read persisted seed data.

PostgreSQL:

- Started only the named disposable `loagma-postgres-m02` container with official `postgres:17-alpine` on port 55432.
- Applied all migrations, ran Django checks, and ran `seed_demo` twice with the same counts/idempotency result.
- Exercised service ingestion and a stage transition against PostgreSQL: application created, stage advanced to Screening with version 2, and two history rows existed.
- Removed only the named disposable container after verification. No unrelated Docker resources were modified.

### Defects found and corrected

1. Django's Python-side FileField constraint validation saw an absent file as a `FieldFile` empty string and rejected valid external URLs. Service field validation now skips duplicate Python constraint evaluation, while the database check correctly handles empty-string/NULL representation.
2. The initial route order allowed `POST /api/applications/upload` to be captured by the detail route and return 405. The upload route now precedes the detail route; multipart creation returned 201 after the correction.
3. Documentation was updated from proposal language to implemented schema/API/verification language.

### Known limitations

- No authentication or authorization; the application is local-demo-only.
- No automated tests by assignment exclusion; verification is manual and command-driven.
- Cross-table job/stage ownership rules are service-level, not ordinary foreign-key constraints.
- SQLite locking differs from PostgreSQL and can return 503 under contention.
- Basic PDF signature validation is not malware scanning; abrupt failures can orphan files.
- Seed command does not reconcile arbitrary manual configuration edits.
- Frontend, Docker Compose packaging, unified static assets, and native bootstrap are not implemented yet.

## Next milestone recommendation

Implement the React/TypeScript/Vite recruiter interface against the documented API. Start with application list/detail, server-side search/filter/pagination, stage transition dialog using returned permissions/version, resume links/download, notes, and unified activity timeline. Keep frontend state aligned with the response schemas and preserve the API as the source of truth for workflow rules.
