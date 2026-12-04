# Assumptions and Open Decisions

This document is maintained during implementation. It records decisions made where the take-home brief, the observed careers form, or the local evaluation environment do not fully specify behavior.

## A-001 - Local demonstration boundary

- **Assumption:** The system is a local demonstration application and will not connect to Loagma production systems or process real applicant data.
- **Why:** No production backend, database schema, credentials, or integration contract was provided, and the assignment explicitly excludes deployment and real integrations.
- **Implementation consequence:** Application ingestion is a documented local REST API, demo data is fictional, and all documentation must state that authentication and authorization are intentionally absent.
- **Limitation:** The API is not suitable for public or production use without an identity, authorization, audit, and deployment design.

## A-002 - Written brief and observed form are both supported

- **Assumption:** The written take-home brief is the minimum contract, while the currently observed Founding Engineer form is an additional role-specific shape.
- **Why:** The brief requires name, email, phone, resume file, optional cover letter, and job; the observed form instead requires city, experience, LinkedIn, project links, and role-specific answers, with a Google Docs resume URL and no visible job selector.
- **Implementation consequence:** The application model supports both an uploaded resume and a validated external resume URL, optional cover letter, common observed fields, project links, and validated role-specific answers. The ingestion boundary identifies the job by route or payload rather than rebuilding the public careers site.
- **Limitation:** No production form adapter or scraping is implemented.

## A-003 - Applicant identity uses normalized email, not an application uniqueness constraint

- **Assumption:** A normalized email identifies the likely applicant record, but the same applicant may submit multiple applications, including reapplications for the same job.
- **Why:** The brief distinguishes an applicant from an application and does not prohibit legitimate reapplications.
- **Implementation consequence:** Applicant has a unique normalized email; Application has no unique applicant/job constraint. Submitted contact fields are snapshotted on each application.
- **Limitation:** Email changes and shared inboxes can cause identity merges or duplicates; no merge UI is in scope.

## A-004 - Role-specific answers use a validated JSON object

- **Assumption:** A small validated JSON object is preferable to a generic question-builder or a growing set of nullable columns for this take-home.
- **Why:** Jobs may ask different open questions, but a generic dynamic form platform is explicitly out of scope and relational question/answer tables add complexity without a demonstrated need.
- **Implementation consequence:** Common searchable fields remain explicit columns. Role-specific answers are stored under stable question keys and validated by job-specific application-service schemas before persistence.
- **Limitation:** Answers are not independently queryable relational rows and schema evolution requires an explicit key/version change.

## A-005 - Stage transitions are explicit data, not a global enum

- **Assumption:** Each job owns its stages and allowed transitions.
- **Why:** The brief requires different pipelines for different jobs and backend validation of transitions.
- **Implementation consequence:** HiringStage and StageTransition are relational records. No transition is permitted unless an enabled row exists for the application's job and current stage.
- **Limitation:** A workflow designer is not implemented; pipeline changes are administrative data changes performed through future controlled endpoints or seed configuration.

## A-006 - Rejection, reopening, and backwards movement are explicit transitions

- **Assumption:** Skips and backwards movement are denied by default; rejection and reopening require configured transitions and a reason where the transition row requires one.
- **Why:** This gives recruiters a predictable audit trail while preserving exceptional operational paths.
- **Implementation consequence:** Transition records carry a transition kind and reason-required flag. Reopen is a normal validated transition from a terminal stage to a configured active stage, recorded in history.
- **Limitation:** There is no role-based approval policy because authentication is excluded.

## A-007 - Application deletion is not a product workflow

- **Assumption:** Applications, stage history, and notes are retained for the local demonstration and are not hard-deleted through the UI.
- **Why:** History is an evaluation criterion and deletion rules were not specified.
- **Implementation consequence:** Foreign keys protect historical records and future APIs will omit delete actions. Deactivation is preferred for jobs and stages.
- **Limitation:** A privacy-retention workflow is not implemented in this take-home.

## A-008 - SQLite is the default developer fallback; PostgreSQL is the Docker target

- **Assumption:** The same Django migrations and application code must run on both databases.
- **Why:** Native setup should be zero-infrastructure while Docker Compose should demonstrate PostgreSQL.
- **Implementation consequence:** The initial schema avoids PostgreSQL-only extensions and uses Django ORM features portable to SQLite. Conditional version updates and transactions are used for concurrency; database-locking differences are documented.
- **Limitation:** SQLite does not provide PostgreSQL's row-lock semantics, so concurrent local writes can surface database-lock errors rather than behave identically.

## A-009 - Hardcoded demonstration administrator

- **Assumption:** `demo-admin` / `Demo Recruiter` is the current actor for notes and stage history.
- **Why:** Login and authorization are explicit exclusions.
- **Implementation consequence:** Activity records store an immutable actor key/display name supplied by server-side application code, not an end-user identity.
- **Limitation:** This is not an authentication or authorization mechanism.

## A-010 - Brand tokens are approximations

- **Assumption:** The proposed colors are inspired by the careers site and are not official Loagma design specifications.
- **Why:** The assignment provides approximate tokens and asks for a purpose-built interface.
- **Implementation consequence:** Frontend tokens will be centralized and easy to replace; no claim of official brand compliance will be made.

## A-011 - Local environment tools are developer prerequisites, not application dependencies

- **Assumption:** Bun and Docker Desktop are local development prerequisites and are not bundled into the repository or required by the native SQLite backend.
- **Why:** The assignment requires Bun-based frontend tooling and a PostgreSQL Docker mode, while the native fallback must remain usable with uv and SQLite.
- **Implementation consequence:** Tool versions and official installation evidence are recorded in project progress/memory; Docker Desktop must be running before Docker Compose commands are attempted.
- **Limitation:** Docker Desktop installation and daemon availability depend on the host Windows virtualization/security configuration and are not controlled by the application repository.
