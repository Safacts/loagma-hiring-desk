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

## Milestone 02 next-step recommendation (superseded)

This recommendation was completed by Milestone 03 below.

## Milestone 03 - recruiter frontend and API integration

**Status:** Implemented in isolated worktree `C:\loagma-dex-m03-frontend` on branch `feat/milestone-03-frontend`; browser verification was performed against the Vite development server and Django API.

### Implemented

- React 19 + TypeScript strict + Vite 8.4.1 recruiter shell with Loagma-inspired warm cream/brown/gold visual tokens, accessible focus states, responsive layout, and explicit local-demo identity.
- Applications inbox with URL-backed search, job/stage filters, submission-date sorting, debounced search, server-side pagination, matching totals, loading/error/empty/background-refresh states, and filter-preserving detail links.
- Candidate detail workspace with original submission snapshots, current applicant identity, resume metadata/access, safe external links, project links, role answers, cover letters, stage/version state, backend-returned transition choices, and unified activity.
- Stage decision controls render only permitted backend transitions, require configured reasons, prevent duplicate submissions, refresh on success, and invalidate/refetch on HTTP 409 without blind retry.
- Append-only note form with blank-note prevention, pending state, unsent text preservation on errors, and activity refresh.
- Job-driven pipeline view using bounded per-stage queries and accurate backend totals; no hardcoded universal pipeline or oversized all-applications response.
- Central relative-URL API client, typed API contracts, query cancellation signals, structured error parsing, and Vite `/api` proxy.

### Verification evidence

- Bun 1.4.5 `bun install` created the committed `frontend/bun.lock` with 48 packages.
- `bun run typecheck` passed.
- `bun run build` passed with Vite 8.4.1, 1,676 transformed modules, 334.33 kB JS and 24.59 kB CSS output before gzip.
- Django system check, `compileall`, `makemigrations --check --dry-run`, migration/seed rerun, `collectstatic`, and Docker Compose config validation passed.
- Manual Brave browser inspection at `http://127.0.0.1:5173/applications` showed the seeded inbox, 33 matching applications, server pagination, search for `Aarav` returning four records, detail review, external resume placeholder behavior, and the configured forward/reject/withdraw transition choices. A reason-required rejection selection disabled confirmation until a reason was entered. Screenshots were captured during this inspection in the local browser session.
- A focused backend correction explicitly updates `Application.updated_at` with the same `event_time` used for stage history when the conditional stage update commits.
- Django now serves a guarded compiled SPA shell and JSON 404 responses for unknown API paths without exposing media files.

### Known limitations

- Browser automation was stopped before a click-based stage mutation could be confirmed because the Windows browser control surface lost URL confidence. The backend stage mutation and the frontend reason/permission states were separately verified; final end-to-end click mutation should be repeated during the independent review.
- The inbox table intentionally has an inner horizontal scroll for its information-dense columns at narrow desktop widths; the surrounding page overflow is clipped and the detail workspace remains responsive.

## Milestone 04 - Docker Compose and native execution

**Status:** Implemented and manually verified in the same isolated worktree.

### Implemented

- Multi-stage `Dockerfile`: Bun frontend build stage, Python 3.12 runtime, locked uv dependency installation, compiled frontend assets, non-root `appuser`, and persistent `/app/media`/`/app/staticfiles` directories.
- `docker-compose.yml` with only `app` and PostgreSQL 17 Alpine services, PostgreSQL readiness healthcheck, localhost-only app binding, app healthcheck, `postgres_data` database volume, and `resume_media` media volume.
- `docker/entrypoint.sh` waits for PostgreSQL, runs migrations, collects static assets, seeds fictional data idempotently, and starts the unified Django application without a persistent Bun/Node server.
- Portable `bootstrap.py` for locked uv sync, Bun lockfile installation, frontend build, relative native data/media/static directories, migrations, collectstatic, seed, and native Django startup. It recognizes the standard Windows user Bun install path when Bun is not on `PATH`.
- README, requirements, assumptions, architecture, and API documentation updated with both startup modes, storage semantics, local-only security boundary, and destructive `down -v` warning.

### Actual verification evidence

- Docker Compose build passed using the committed multi-stage Dockerfile. The first build attempt exposed only a workstation PATH issue for Docker Desktop's credential helper; rerunning with the already-installed official Docker resources directory on the command PATH succeeded. No system configuration was changed.
- `docker compose up -d` applied all migrations, collected 130 static files, seeded 33 applications/11 notes, and reached healthy app/database states. The PostgreSQL service published no host port; the app published only `127.0.0.1:8000`.
- Docker API/UI smoke passed for health, 33-application discovery, Swagger docs, compiled frontend route, upload/download of a temporary fictional PDF, note creation, a forward stage change (version 1→2), and a stale repeat mutation (409). The temporary application, note/history records, and media file were removed explicitly; the Docker database returned to 33 applications, 11 notes, 104 histories, and 16 resume files.
- `docker compose restart app` and `docker compose up -d --force-recreate app` preserved the seeded records, a stage decision at Screening/version 2, three activity events, and the uploaded resume before the temporary verification record was removed. The startup logs showed `created=0, existing_preserved=33, notes_created=0` on rerun.
- Native `python -m uv run bootstrap.py` (equivalent to the documented `uv run bootstrap.py` where the uv executable is on PATH) passed Bun lockfile installation, Vite build, SQLite migrations, collectstatic, seed, and unified Django startup. Browser/API smoke returned frontend 200 and 33 applications. A second bootstrap preserved the same 33 applications and exited cleanly on Ctrl+C.
- Compose-managed volumes remained present after `docker compose down` and were not removed with `down -v`.

### Post-Milestone 04 Windows checkout fix - 05-12-2026

- A fresh Windows checkout reproduced `exec /entrypoint.sh: no such file or directory` after a successful Compose build and healthy PostgreSQL startup. The script was present, but its Windows CRLF line ending made the Linux shebang resolve to an invalid interpreter path.
- The Dockerfile now strips trailing carriage returns from the copied entrypoint before setting its executable permissions. This keeps the repository checkout Windows-friendly without changing the runtime command or deleting persistent volumes.

## Milestone 05 - final defect correction and release verification

**Status:** Implemented and manually verified in isolated worktree; final Docker, native, API and browser evidence is recorded below.

### Implemented

- Added `Application.submitted_phone_normalized` with migration `0003_application_submitted_phone_normalized`; existing submitted snapshots are backfilled without using mutable Applicant phone data. Phone input now accepts formatting but requires 7-15 digits after formatting removal and returns `invalid_phone` 422 before database writes.
- Application search matches phone-like queries against the normalized submitted snapshot while preserving raw submitted phone display and reapplication history. Out-of-range pages clamp to a valid response page.
- Missing stage mutations now return the structured 404 domain envelope. Applicant resolution relies on Django's internal `get_or_create` savepoint rather than masking unrelated integrity errors. Advertised transitions reuse service eligibility validation.
- Retained stage-change success/conflict feedback across refetches, added dismissal and live-region semantics, made mobile navigation functional, kept desktop navigation sticky, grouped pipeline active/terminal stages responsively, and moved hiring actions above the narrative.
- Added recruiter-facing terminology, clickable safe LinkedIn links, compact inbox styling, disabled-stage guidance, duplicate clear-control removal, query retry rules for permanent client errors, an original favicon, `.gitattributes` LF rules, and richer fictional Leela Thomas local-PDF demo content.

### Initial verification evidence

- `python -m uv sync --locked`, `bun install --frozen-lockfile`, frontend typecheck/build, Django checks, `makemigrations --check --dry-run`, and Python compilation passed in isolated worktree `C:\loagma-dex-m05`.
- Fresh isolated SQLite migration and two seed runs passed: first `created=33, notes_created=11`; second `created=0, existing_preserved=33, notes_created=0`. The normalized submitted-phone field was populated.
- Isolated HTTP smoke confirmed formatted/unformatted/country-code phone searches return the same two Kabir Shah reapplications, invalid 40-digit phone input returns 422, and a valid missing application UUID stage mutation returns 404. Combined job/stage filtering remains server-side and was exercised with the seeded data.

### Final Milestone 05 verification evidence

- SQLite backend verification covered stage success/stale conflict, required reasons, configured rejection/reopening, inactive and cross-job transition rejection, activity and notes, controlled PDF resume access, rollback on failed history insertion, reapplication snapshots, and persistence after restart. No model changes remained after migration checks.
- PostgreSQL verification used the disposable Compose project `loagma-m05-verify` with PostgreSQL 17 Alpine. The app and database became healthy, migrations and seed completed, the same phone/404/422 checks passed, same-email concurrent submissions produced two Applications for one Applicant, and competing stage updates produced exactly one 200 and one 409 with one new history event. Upload/download, notes, activity, restart/recreate persistence and seed preservation also passed. The disposable project and volumes were removed afterward; the main project's volumes were not touched.
- A fresh git clone at `C:\loagma-m05-fresh-native` ran `LOAGMA_PORT=8107 python -m uv run bootstrap.py` twice. The first run seeded 33 applications; after creating one temporary application and note, the second run preserved 34 applications and the note, with no duplicate seed records. The disposable clone was removed after verification.
- Final browser inspection against the isolated native server verified the inbox, phone search results, candidate detail layout, safe LinkedIn link rendering, backend-driven hiring actions, activity presentation, both job pipeline views, and the narrow-viewport accessible mobile navigation drawer. The browser control surface did not provide filesystem screenshot exports in this run; earlier review screenshots remain external to the repository.
- Final build checks passed: `uv lock --check`, `python -m uv run python backend/manage.py check`, `makemigrations --check --dry-run`, `python -m compileall -q backend`, `bun install --frozen-lockfile`, `bun run typecheck`, `bun run build`, and `git diff --check`.

### Remaining verification boundary

- Exact 1440x900, 1280x800 and 390x844 screenshot files were not generated by the available browser-control surface. Responsive behavior was inspected at a narrow viewport and the CSS uses explicit desktop/mobile breakpoints. No production deployment, authentication, automated test suite or real applicant data is included.

### Post-release pipeline recovery patch - 2026-12-05

- A persistent browser URL containing a stale `job` query parameter could request a job ID no longer present in the current database and show `Pipeline unavailable`, even though `/api/jobs` was healthy. `PipelinePage` now validates the requested job against the fetched jobs and falls back to the first active job before requesting stages; it also repairs the URL query parameter with `replaceState` semantics.
- Verified with the stale URL `http://127.0.0.1:8000/pipeline?job=85a97a0d-b0ef-4fe7-8905-febbb5684c7d`: the compiled Docker frontend loaded the Founding Engineer pipeline with Applied, Screening and Hired stages instead of the error state. Docker app/database health remained green and seed output preserved all 33 applications.

### Final release hotfix - 2026-12-05

- R-01: guarded the pagination URL synchronization effect against React Query placeholder and in-flight responses while retaining `keepPreviousData`. Browser verification from page 1 to page 2, back to page 1, direct `page=2`, repeated navigation, and `page=99` clamping passed without impossible ranges.
- R-02: added a narrow `/favicon.svg` handler that serves the compiled local favicon without weakening API, static-file or SPA fallback protections. Vite development, Docker unified runtime, and native unified runtime each returned `200 image/svg+xml`; `/api/not-a-real-route` remained `404`.
- R-03: closed mobile sidebars now use `visibility:hidden` and `pointer-events:none` at the mobile breakpoint, so hidden links are absent from the accessibility tree and cannot receive keyboard focus. Browser inspection verified the closed drawer exposes no sidebar links, opening exposes navigation and focuses the drawer close control, and Escape removes the drawer again.
- Verification passed: `python -m uv run python backend/manage.py check`, `bun run typecheck`, `bun run build`, and `git diff --check`. The root Docker image was rebuilt with `docker compose up -d --build` without deleting volumes; seed output preserved 33 applications.
