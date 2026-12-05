# Assumptions and Implementation Decisions

This document is maintained incrementally. Each entry distinguishes the written take-home brief, observations from the public careers form, and independent implementation choices for this local demonstration.

## A-001 - Local demonstration boundary

- **Source:** Project safety decision.
- **Assumption:** The system is a local demonstration and will not connect to, scrape, modify, or ingest from Loagma production.
- **Why:** No production backend, database schema, credentials, or integration contract was provided. The assignment also excludes deployment and real integrations.
- **Implementation consequence:** Ingestion is a documented local REST API; seed data is fictional; authentication and authorization are intentionally absent.
- **Limitation:** The API is not suitable for public or production use without identity, authorization, audit, retention, and deployment design.

## A-002 - Written brief and observed form are both supported

- **Source:** Written brief plus observed public Founding Engineer form.
- **Assumption:** The written brief is the minimum generic contract. The observed form is a second, role-specific validation profile.
- **Why:** The brief requires name, email, phone, resume file, optional cover letter, and job. The observed form additionally requires city, free-text experience, project links, and two role answers, and uses a Google Docs resume URL without a visible job selector.
- **Implementation consequence:** `GENERIC` and `FOUNDING_ENGINEER_FORM` create the same `Application` record. Common observed fields are optional for generic submissions; Founding Engineer fields are required only for the observed profile.
- **Limitation:** No production form adapter or public careers website is implemented.

## A-003 - Applicant identity and repeat applications

- **Source:** Independent data-model choice based on the brief.
- **Assumption:** A trimmed, case-folded email identifies the likely Applicant; it is not proof of a person. Legitimate reapplications are allowed, including multiple applications for the same job.
- **Why:** The brief distinguishes Applicant from Application and does not provide an idempotency key or a no-reapplication rule.
- **Implementation consequence:** `Applicant.email_normalized` is unique; `Application` has no `(applicant, job)` uniqueness constraint. Every application stores submitted name, email, phone, resume, experience, and answers as snapshots. A repeated submission may still create another application in this version.
- **Current-profile policy:** A later submission updates the Applicant's current display name, email, phone, and normalized phone; it never rewrites an existing application's snapshots.
- **Limitation:** Shared inboxes, changed emails, and accidental duplicate requests can still produce false merges or duplicate applications. No merge or request-idempotency workflow is in scope.

## A-004 - Role-specific answers use validated JSON

- **Source:** Independent simplicity choice.
- **Assumption:** A bounded JSON object with stable keys is preferable to a generic dynamic form engine or new relational question tables.
- **Why:** Only a small fixed set of role questions is needed for this take-home; the brief explicitly excludes a complex workflow/form designer.
- **Implementation consequence:** `role_answers` defaults to a callable empty dict. Unknown keys are rejected. Founding Engineer requires `hardest_production_problem` and `why_should_hire`; the local Sales Executive seed profile allows documented illustrative keys but does not require them. `answer_schema_version` is stored for explicit future evolution.
- **Limitation:** Answers are not independently queryable rows. A new question requires an explicit schema-key/version change.

## A-005 - Stage configuration and StageTransition

- **Source:** Job-specific pipelines are a suggested feature selected for the demonstration; they are not a Loagma-mandated schema.
- **Assumption:** Each Job owns its active stages and enabled transition graph.
- **Why:** Ordered stages alone cannot safely express rejection, withdrawal, reopening, permitted backwards movement, or intentionally skipped stages.
- **Implementation consequence:** `HiringStage` and `StageTransition` are relational records. An enabled transition must be found for the application's job and current stage. Configuration is supplied by validated seed/configuration code; no unrestricted pipeline-editing API exists.
- **Limitation:** A workflow designer and admin configuration UI are out of scope.

## A-006 - Initial-stage policy

- **Source:** Approved Milestone 02 correction.
- **Assumption:** A job must have exactly one active, non-terminal initial stage before it can accept an application.
- **Implementation consequence:** The database partial unique constraint enforces at most one active initial stage per job; row-local checks prohibit inactive or terminal initial stages. The ingestion service enforces the remaining exactly-one rule before creating an application.
- **Limitation:** Cross-row exact-one validation cannot be expressed by the portable row-local checks alone; malformed configuration is rejected at ingestion time.

## A-007 - Stage outcome and transition policies

- **Source:** Independent explicit policy required before implementation.
- **Assumption:** Forward transitions move to a later ordered stage and may end only in Hired. Rejection targets a Rejected terminal stage; withdrawal targets Withdrawn. Backward transitions must be configured and require a reason. Reopen is configured from Rejected or Withdrawn to an active non-terminal stage and requires a reason. No skip, self-transition, or unconfigured movement is allowed.
- **Implementation consequence:** The service validates transition kind, destination outcome, stage ownership, activity, and reason. Every accepted transition creates immutable history.
- **Limitation:** These are local demonstration policies, not Loagma's official HR policy.

## A-008 - SQLite and PostgreSQL

- **Source:** Independent technology choice for this take-home.
- **Assumption:** SQLite is the zero-infrastructure native fallback and PostgreSQL is the disposable Docker verification target. Bun and Docker are our implementation/developer choices, not Loagma requirements.
- **Implementation consequence:** One Django migration history serves both databases. The schema uses portable UUID, JSON, foreign-key, check, and conditional-unique features. SQLite write locking is surfaced as a recoverable 503 when it reports `locked`/`busy`; it is not translated into a stale-version conflict.
- **Limitation:** SQLite does not provide PostgreSQL-equivalent row-lock semantics. The conditional version update is the primary concurrency guard.

## A-009 - Application stage version

- **Source:** Approved Milestone 02 correction.
- **Assumption:** `Application.stage_version` describes only current hiring-stage state, not every application mutation.
- **Implementation consequence:** A stage mutation requires `target_stage_id`, `expected_stage_id`, and `expected_stage_version`; the update is conditional on both current stage and version, then increments the version and inserts history in one `transaction.atomic()` block. Notes do not increment it. A stale mutation returns 409 and creates no history.

## A-010 - Resume sources and local storage

- **Source:** Written file requirement plus observed external URL requirement.
- **Assumption:** Each accepted application has exactly one resume source. Uploaded resumes are PDF-only, limited to 5 MiB, and receive generated unique storage names. External sources must be HTTPS URLs and are never fetched by the server.
- **Implementation consequence:** The service validates source exclusivity, extension, size, and the basic `%PDF-` signature. The database constraint treats an absent Django `FileField` as its verified empty-string/NULL storage representation. Uploaded files are served only through the application resume endpoint with attachment headers; no public media route is configured. Newly written files are deleted if database persistence fails.
- **Limitation:** The signature check is not malware scanning. An abrupt process failure can still leave an orphaned file; a reconciliation subsystem is intentionally deferred. External links can later become inaccessible.

## A-011 - Hardcoded demonstration actor

- **Source:** Explicit assignment exclusion of login/authentication.
- **Assumption:** `demo-admin` / `Demo Recruiter` is the actor for notes and stage history.
- **Implementation consequence:** Actor values are server-generated and cannot be supplied by ingestion or stage mutation clients.
- **Limitation:** This is not authentication or authorization.

## A-012 - Optional LinkedIn and observed fields

- **Source:** Website observation.
- **Assumption:** LinkedIn is optional. Current city and experience are required only for `FOUNDING_ENGINEER_FORM`; project links and role answers are preserved per application.
- **Implementation consequence:** `experience_text` is bounded free text (not an integer), preserving values such as `2.5 years`, `6 months`, `1 year 8 months`, and `Fresher`. Generic submissions may omit all observed extras.

## A-013 - Brand tokens

- **Source:** Approximation from screenshots and assignment guidance.
- **Assumption:** Warm cream, brown, and gold colors are brand-inspired approximations, not verified official Loagma design specifications.
- **Implementation consequence:** Future frontend tokens will be centralized and replaceable; no official-brand compliance claim is made.

## A-014 - Seed data and verification

- **Source:** Independent evaluation choice.
- **Assumption:** Seed data is fictional, idempotent, and non-destructive.
- **Implementation consequence:** `seed_demo` creates two pipelines and 33 applications, preserves existing seed applications/stage decisions/notes on rerun, and includes both local PDF and external-link examples. Seed contact values use `example.test` and are not real resumes.
- **Limitation:** The command does not reconcile arbitrary manual edits to configuration; it only creates missing seed configuration and records.

## A-015 - Production integration and deliverables

- **Source:** Assignment boundary.
- **Assumption:** Live production integration is outside scope because no integration contract or access was provided. The repository and assignment submission remain owner-controlled.
- **Implementation consequence:** No live applicant data, credentials, scraping, email provider, deployment, or submission action is included. The repository now contains the local-only recruiter frontend, Docker Compose packaging, and native bootstrap, but publication of the assignment and official submission remain owner-controlled.

## A-016 - Frontend state and API source of truth

- **Source:** Independent implementation choice for Milestones 03–04.
- **Assumption:** React Query is sufficient for server state; URL search parameters are sufficient for inbox filters; the backend remains authoritative for search, pagination, current stage, permitted transitions, stage versions, and error semantics.
- **Why:** The recruiter workflows are read/write API workflows rather than a large client-side state machine. Avoiding Redux and client-derived workflow rules keeps the live interview surface understandable.
- **Implementation consequence:** `frontend/src/lib/api.ts` centralizes relative API requests and structured errors. The inbox debounces search, sends job/stage/sort/page parameters to Django, and preserves useful filter state when returning from detail. Detail actions render only backend-returned transitions and refresh after successful mutations or stale 409 responses.
- **Limitation:** Browser state is not persisted across a full browser restart. No authentication or multi-recruiter conflict UI exists beyond backend stage-version protection.

## A-017 - Pipeline visualization query strategy

- **Source:** Independent implementation choice.
- **Assumption:** The pipeline view must not assume that one oversized paginated response contains all applications.
- **Implementation consequence:** It fetches each configured stage with bounded page size and displays the backend total. A stage with more results links to the filtered applications inbox rather than silently truncating the count.
- **Limitation:** The view is intentionally a read-focused stage board; drag-and-drop and bulk actions are out of scope.

## A-018 - Same-origin compiled frontend

- **Source:** Approved runtime architecture.
- **Assumption:** Django should serve the compiled React shell and WhiteNoise should serve hashed assets for evaluator mode; Vite remains a development-only server.
- **Implementation consequence:** Production Vite base is `/static/`; Django adds a guarded extensionless SPA fallback and returns JSON 404s for unknown API paths. `/static`, `/media`, and files are never handled by the React fallback.
- **Limitation:** The fallback requires `frontend/dist/index.html` to exist. Native/Docker startup builds or copies it before serving.

## A-019 - Local runtime storage separation

- **Source:** Independent local execution choice.
- **Assumption:** Docker/PostgreSQL and native/SQLite are separate demonstrations with separate persistence.
- **Implementation consequence:** Compose uses named volumes `postgres_data` and `resume_media`. Native uses `data/db.sqlite3` and `media/resumes/`. Switching modes does not copy or synchronize records or resumes.
- **Limitation:** Named volumes are not backups; `docker compose down -v` deletes the Compose-managed volumes. No recovery or export subsystem is implemented.

## A-020 - Local-only runtime server

- **Source:** Assignment excludes deployment.
- **Assumption:** Django's local `runserver` is an acceptable lightweight single-process evaluator server for this take-home; the provided Compose binding is localhost-only.
- **Implementation consequence:** The Docker entrypoint starts the unified app without a persistent Node/Bun server or an Nginx service. README labels the setup a local demonstration and not production deployment guidance.
- **Limitation:** A production deployment would require a hardened WSGI/ASGI process, authentication/authorization, secrets management, backups, observability, and a proper public media policy.

## A-021 - Locked frontend toolchain

- **Source:** Independent tooling choice authorized by the assignment.
- **Assumption:** Bun 1.4.5, Vite 8.4.1, React 19.3.1, TypeScript 7.0.2, Tailwind 4.3.5, TanStack Query 5.108.4, React Router 7.18.7, and Lucide 0.511.0 are the verified frontend versions for this repository.
- **Implementation consequence:** `frontend/package.json` pins exact versions and `frontend/bun.lock` is committed. Typecheck and production build are run from `frontend/` using Bun.
- **Limitation:** Vite 8's documented Node compatibility remains relevant to its plugin/toolchain even though Bun performs the package installation and build on this workstation; Node 24.17.0 is available and satisfies the verified range.

## A-022 - Submitted phone search and validation

- **Source:** Milestone 05 defect correction based on independent review.
- **Assumption:** The raw phone submitted with an application must remain unchanged for recruiter review, while a separate normalized snapshot should support practical search.
- **Why:** Applicant phone is mutable current identity data and cannot safely answer historical application searches. Formatting differences such as `+91 90000 00003` versus `9000000003` should not hide a submission.
- **Implementation consequence:** The application stores `submitted_phone_normalized` as `+` plus 7-15 digits after removing formatting characters. The service rejects inputs outside that bounded range with `invalid_phone` before database writes. Phone-like list searches match the application snapshot, including partial digits and country-code forms. Migration 0003 backfills existing records and aborts rather than silently rewriting an invalid persisted value.
- **Limitation:** This is formatting normalization only, not full E.164 or country-specific phone validation. Applicant current-phone updates remain independent of historical application snapshots.

## A-023 - Reviewer runtime and responsive polish

- **Source:** Milestone 05 independent review corrections.
- **Assumption:** The recruiter UI should retain decision feedback through authoritative refetches and provide the same primary navigation at mobile widths without adding authentication or a new runtime service.
- **Implementation consequence:** React Query retains successful/conflict stage messages until dismissal, a new action, or application navigation; mobile navigation uses an accessible drawer; pipeline stages are grouped into active progression and terminal outcomes using backend metadata; permanent client errors are not retried automatically.
- **Limitation:** The local demonstration still has one hardcoded actor and no authenticated multi-user presence model. The pipeline remains read-focused with no drag-and-drop.
