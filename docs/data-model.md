# Data Model Proposal

## Status

Proposed for review before domain models and migrations are implemented. This document is the source of truth for the initial relational design; it intentionally contains no migration code in Milestone 01.

## Design principles

1. Keep Applicant identity separate from an Application submission.
2. Permit reapplications and preserve submitted snapshots.
3. Make job pipelines data-driven through stages and explicit transitions.
4. Keep common search/review fields relational and role-specific open answers in a validated JSON object.
5. Protect historical records by default and avoid destructive UI flows.
6. Use Django-portable types and constraints that behave on both PostgreSQL and SQLite.

## Review clarifications and proposed improvements

The following clarifications make the initial proposal explicit without authorizing domain-model implementation yet. They preserve the original entity boundaries and are marked as implementation guidance for Milestone 02 review.

### Defaults

- All UUID primary keys default to a server-side `uuid4` value and are not client-supplied as identity keys.
- `created_at`, `updated_at`, `submitted_at`, and activity timestamps default to the timezone-aware server clock. `updated_at` changes on each accepted mutation.
- `Job.is_active`, `HiringStage.is_active`, `StageTransition.is_enabled`, and `StageTransition.reason_required` default to `true`, `true`, `true`, and `false` respectively unless seed data explicitly says otherwise.
- `HiringStage.is_initial`, `HiringStage.is_terminal`, and `Application` optional fields default to `false`/`NULL` as appropriate. `sort_order` is explicitly supplied by seed/configuration rather than inferred from row order.
- `Application.version` defaults to `1` and must remain positive.
- `Application.answer_schema_version` defaults to `1`.
- `Application.source` defaults to `local_api` for ingestion; seed commands explicitly use `seed`.
- `project_links` defaults to an empty JSON list and `role_answers` defaults to an empty JSON object after schema validation. The database must not receive ambiguous null/list/object shapes.
- Absent resume sources are normalized to database `NULL`, not an empty string, before the exactly-one-source check is evaluated.

### Database-enforced constraints versus service validation

The implementation should use database constraints where a row-local, portable rule is clear, and application services where a rule spans rows or requires file/JSON semantics.

**Database constraints / indexes:** primary keys; foreign keys; `Applicant.email_normalized` unique; `Job.slug` unique; `(HiringStage.job_id, code)` unique; `(StageTransition.from_stage_id, to_stage_id)` unique; `Application.version >= 1`; `Application.years_experience IS NULL OR years_experience >= 0`; non-negative stage `sort_order`; `StageTransition.from_stage_id <> to_stage_id`; non-empty bounded note bodies at the API/model layer; and the normalized resume-source invariant `(resume_file IS NOT NULL) <> (resume_url IS NOT NULL)` when absent file paths are stored as `NULL`. Composite query indexes are described under each entity.

**Application-service validation:** exactly one active initial stage per Job; stage/job ownership for `Application.current_stage`, `StageTransition.from_stage`, `StageTransition.to_stage`, and history rows; transition kind compatibility; reason requirements; role-answer key/schema validation; URL and uploaded-file content validation; initial-stage creation; immutable history; actor assignment; and the conditional version update. A portable SQL CHECK constraint cannot safely compare the `job_id` of two separate foreign-key rows, and JSON object keys/files require typed application validation.

The service must validate cross-row rules inside the same transaction used for the mutation. Model `clean()` validation is useful for administrative tooling, but it is not the sole protection for API writes.

### Stage ownership and cross-job restrictions

`StageTransition.job_id` is retained as an explicit ownership/scope column. The transition service loads both stage rows and rejects the record unless `from_stage.job_id == to_stage.job_id == transition.job_id`; it also rejects transitions involving inactive stages unless the policy explicitly permits an existing application to leave a deactivated stage. The same ownership check applies when an Application or history row references a stage.

PostgreSQL and SQLite can represent composite foreign keys, but Django does not provide a simple portable composite-FK mapping for this model. Adding database triggers or a third-party composite-field dependency would obscure the take-home's core logic, so cross-job consistency is deliberately an atomic service invariant rather than silently assumed from the duplicated `job_id`.

### Stage renames, deactivation, and historical readability

- `HiringStage.code` is an immutable stable key within a job. It is never reused for a different meaning.
- `HiringStage.name` may be corrected for current recruiter display, but a history event should preserve `from_stage_name_snapshot` and `to_stage_name_snapshot` values captured at event creation. **Proposed improvement:** add these two bounded text columns to `ApplicationStageHistory` before migrations are written.
- Deactivating a stage prevents new applications and new transitions into it unless explicitly allowed for cleanup. It does not delete the stage, break foreign keys, or remove history.
- Existing applications currently in a deactivated stage can leave only through an explicit enabled transition. A stage used by an application or history row is not hard-deleted.
- If a stage is renamed, APIs can return both the current stage relation and the historical snapshot so an audit timeline remains understandable even after later configuration changes.

### Terminal stages, reopening, and backwards movement

`is_terminal` describes the stage's normal outcome; it does not bypass transition validation. A rejection stage is terminal with `terminal_outcome = rejected`, while `Hired` may be terminal with `terminal_outcome = hired`. A reopen or backward path is a normal `StageTransition` row with `transition_kind = reopen` or `backward` and `reason_required = true`. No global `can_reopen` flag or implicit sort-order movement is used.

The transition service rejects terminal-to-active movement unless that explicit edge exists. A rejection reason is required even when the destination is a terminal stage. Reopening records a new history row and never edits the prior rejection event.

### Optimistic concurrency and atomic history

Every stage mutation carries the caller's expected `Application.version` and expected current-stage ID. Inside `transaction.atomic()` the service validates the transition, then performs a conditional update equivalent to:

```text
UPDATE application
SET current_stage_id = :to_stage, version = version + 1, updated_at = :now
WHERE id = :application_id
  AND current_stage_id = :expected_from_stage
  AND version = :expected_version
```

Exactly one updated row is required. Zero rows becomes a conflict response (HTTP 409), and no history row is written. On success, the service inserts one immutable `ApplicationStageHistory` row in the same transaction; any insert failure rolls back the current-stage update. PostgreSQL may additionally use `select_for_update()`. SQLite's row-lock behavior differs, so the conditional update remains mandatory and a database-lock error is surfaced rather than silently retried.

### Resume file and database consistency

Local file storage is not transactional. The ingestion service must therefore:

1. Validate file type, size, extension/content expectations, and safe generated storage name before persistence.
2. Write the file to a private deterministic path before inserting the Application row. The download endpoint only exposes files referenced by a valid application record, so an unreferenced staged file is not public.
3. Enter the database transaction, create the Application with the final relative path, and commit the initial history row.
4. If validation or the database transaction fails, delete the newly written file and report cleanup failure loudly if deletion itself fails. Do not leave a successful-looking application pointing at a missing file.
5. Provide a future reconciliation command that removes private files not referenced by an Application; crash recovery is the reason this is a documented operational boundary rather than an assumption.

Writing the file before the database commit means a successful commit always has a file already present. A process crash can leave an unreferenced private file, but cannot make a committed application point to a file that has not been created. External resume URLs do not trigger downloads or file-storage side effects. Resume replacement is not a Milestone 02 workflow; if added later, it must use the same staged-write/rollback/reconciliation policy.

### Why StageTransition is justified

An ordered-stage-only model is sufficient for a linear toy pipeline, but it cannot express the actual assignment policies without hidden special cases: different jobs need different stages, rejection may be reachable from several active stages, reopening may return to a specific stage, and backward movement must require a reason. Explicit `StageTransition` rows make the allowed graph inspectable, backend validation straightforward, and policy changes data-driven. The additional table is therefore justified for this assignment; it is smaller and more understandable than a generic workflow designer.

## Entities and fields

### Applicant

**Purpose:** A likely person identity shared by multiple applications.

| Field | Type | Required | Notes |
|---|---|---:|---|
| `id` | UUID primary key | yes | Generated by Django; SQLite stores it in a portable text representation. |
| `full_name` | varchar(200) | yes | Current normalized display name; application snapshot preserves submitted value. |
| `email` | varchar(320) | yes | Current display value. |
| `email_normalized` | varchar(320), unique | yes | Trimmed and case-folded identity key. |
| `phone` | varchar(40) | yes | Current display value. |
| `phone_normalized` | varchar(40) | yes | Search/duplicate hint; not unique because shared numbers are possible. |
| `created_at` | timezone-aware datetime | yes | Server generated. |
| `updated_at` | timezone-aware datetime | yes | Server generated. |

Indexes: unique `email_normalized`; index `phone_normalized`; optional name index for database-assisted search.
Deletion: `PROTECT` while applications refer to the applicant.
Invariant: identity lookup uses normalized email; it never prevents a new Application.

### Job

**Purpose:** A position to which applications are submitted.

| Field | Type | Required | Notes |
|---|---|---:|---|
| `id` | UUID primary key | yes | Generated. |
| `slug` | varchar(120), unique | yes | Stable ingestion/filter key, e.g. `founding-engineer`. |
| `title` | varchar(200) | yes | Display title. |
| `description` | text | no | Internal/local description. |
| `is_active` | boolean | yes | Deactivate instead of deleting used jobs. |
| `created_at` | timezone-aware datetime | yes | Server generated. |
| `updated_at` | timezone-aware datetime | yes | Server generated. |

Indexes: unique slug; `(is_active, title)`.
Deletion: `PROTECT` once referenced by applications/stages; no delete endpoint in scope.

### HiringStage

**Purpose:** A stage owned by one Job.

| Field | Type | Required | Notes |
|---|---|---:|---|
| `id` | UUID primary key | yes | Generated. |
| `job_id` | FK Job | yes | Stage ownership boundary. |
| `code` | varchar(80) | yes | Stable per-job key. |
| `name` | varchar(120) | yes | Recruiter-facing name. |
| `sort_order` | positive integer | yes | Display ordering only; not sufficient to authorize transitions. |
| `is_initial` | boolean | yes | Exactly one active initial stage per job. |
| `is_terminal` | boolean | yes | Terminal display state; transitions still govern behavior. |
| `terminal_outcome` | enum/text nullable | no | `hired`, `rejected`, `withdrawn`, or null. |
| `is_active` | boolean | yes | Deactivation preserves history. |

Constraint: unique `(job_id, code)` and at most one `is_initial=true` per job enforced by application validation because a portable conditional unique constraint is less predictable across SQLite versions.
Deletion: `PROTECT` when referenced by Application or history.
Invariant: an Application's current stage must belong to its Job.

### StageTransition

**Purpose:** An explicit permitted edge in a job pipeline. This additional entity is justified because ordering alone cannot represent skips, backwards moves, rejection, or reopening safely.

| Field | Type | Required | Notes |
|---|---|---:|---|
| `id` | UUID primary key | yes | Generated. |
| `job_id` | FK Job | yes | Denormalized owner for scoped queries and validation. |
| `from_stage_id` | FK HiringStage | yes | Source stage. |
| `to_stage_id` | FK HiringStage | yes | Destination stage. |
| `transition_kind` | enum/text | yes | `forward`, `backward`, `reject`, `reopen`, or `withdraw`. |
| `reason_required` | boolean | yes | Backend enforces this, not only the UI. |
| `is_enabled` | boolean | yes | Allows policy changes without deleting history. |
| `label` | varchar(120) | no | Optional UI explanation. |

Constraint: unique `(from_stage_id, to_stage_id)`; service validation requires both stages and `job_id` to agree.
Deletion: `PROTECT` after history exists; disabling is preferred.

### Application

**Purpose:** One submission by an Applicant for one Job. This is the primary review record and may exist more than once for the same applicant/job pair.

| Field | Type | Required | Notes |
|---|---|---:|---|
| `id` | UUID primary key | yes | Generated. |
| `applicant_id` | FK Applicant | yes | Identity link. |
| `job_id` | FK Job | yes | Applied position. |
| `current_stage_id` | FK HiringStage | yes | Must belong to the same job. |
| `version` | positive integer | yes | Starts at 1; conditional stage updates detect conflicts. |
| `submitted_at` | timezone-aware datetime | yes | Sort/filter field. |
| `updated_at` | timezone-aware datetime | yes | Server generated. |
| `submitted_name` | varchar(200) | yes | Original submission snapshot. |
| `submitted_email` | varchar(320) | yes | Original snapshot. |
| `submitted_phone` | varchar(40) | yes | Original snapshot. |
| `current_city` | varchar(160) | no | Observed Founding Engineer field. |
| `years_experience` | non-negative small integer | no | Observed field; nullable for generic brief applications. |
| `linkedin_url` | validated URL | no | Observed optional field. |
| `resume_file` | Django file path nullable | no | Uploaded resume source. Not publicly exposed. |
| `resume_url` | validated URL nullable | no | External linked resume source; not downloaded. |
| `cover_letter` | text nullable | no | Written brief field. |
| `project_links` | JSON list of validated URL strings | no | One link per line at ingestion; stored per application. |
| `role_answers` | JSON object | no | Stable validated question keys and answer strings. |
| `answer_schema_version` | small integer | yes | Supports explicit role-answer schema evolution. |
| `source` | short text choice | yes | `local_api` or `seed` for the demonstration. |

Constraints/invariants:

- Exactly one of `resume_file` and `resume_url` is required for an accepted application; the API validates this because portable database CHECK behavior around file fields is limited.
- `resume_file` and `resume_url` are mutually exclusive.
- `current_stage_id` belongs to `job_id`.
- `years_experience` is non-negative when present.
- `role_answers` must be an object with job-specific stable keys; arbitrary dynamic questions are rejected.
- No unique `(applicant_id, job_id)` constraint: legitimate reapplications are allowed.

Indexes: `(job_id, current_stage_id, submitted_at DESC)` for the main list; `submitted_at DESC`; applicant/job foreign-key indexes; optional functional/search indexes are implemented in application code for SQLite compatibility.
Deletion: `PROTECT` from Applicant and Job; application delete is not a product workflow so history is retained.

### ApplicationStageHistory

**Purpose:** Immutable audit history of initial placement and every accepted stage change.

| Field | Type | Required | Notes |
|---|---|---:|---|
| `id` | UUID primary key | yes | Generated. |
| `application_id` | FK Application | yes | Parent submission. |
| `from_stage_id` | FK HiringStage nullable | no | Null only for initial placement. |
| `to_stage_id` | FK HiringStage | yes | New/current stage at event time. |
| `transition_kind` | short text | yes | `initial` or the configured transition kind. |
| `reason` | text nullable | no | Required by policy for configured transitions. |
| `actor_key` | varchar(80) | yes | `demo-admin` for this assignment. |
| `actor_display_name` | varchar(160) | yes | `Demo Recruiter`. |
| `changed_at` | timezone-aware datetime | yes | Server generated. |

Indexes: `(application_id, changed_at)`.
Deletion: `PROTECT` application and referenced stages; no update/delete endpoint.
Invariant: history insertion and current-stage update share one transaction.

### ApplicationNote

**Purpose:** Application-specific internal recruiter feedback.

| Field | Type | Required | Notes |
|---|---|---:|---|
| `id` | UUID primary key | yes | Generated. |
| `application_id` | FK Application | yes | Parent submission. |
| `body` | text | yes | Non-empty, bounded by API validation. |
| `actor_key` | varchar(80) | yes | `demo-admin`. |
| `actor_display_name` | varchar(160) | yes | `Demo Recruiter`. |
| `created_at` | timezone-aware datetime | yes | Server generated. |

Indexes: `(application_id, created_at)`.
Deletion: `PROTECT` application; notes are append-only for the demonstration.

## Relationships

```mermaid
erDiagram
    APPLICANT ||--o{ APPLICATION : submits
    JOB ||--o{ APPLICATION : receives
    JOB ||--|{ HIRING_STAGE : owns
    JOB ||--o{ STAGE_TRANSITION : configures
    HIRING_STAGE ||--o{ STAGE_TRANSITION : from
    HIRING_STAGE ||--o{ STAGE_TRANSITION : to
    APPLICATION }o--|| HIRING_STAGE : current_stage
    APPLICATION ||--|{ APPLICATION_STAGE_HISTORY : records
    HIRING_STAGE ||--o{ APPLICATION_STAGE_HISTORY : from_stage
    HIRING_STAGE ||--o{ APPLICATION_STAGE_HISTORY : to_stage
    APPLICATION ||--o{ APPLICATION_NOTE : has

    APPLICANT {
        uuid id PK
        string email_normalized UK
        string full_name
        string email
        string phone
    }
    JOB {
        uuid id PK
        string slug UK
        string title
        boolean is_active
    }
    HIRING_STAGE {
        uuid id PK
        uuid job_id FK
        string code
        int sort_order
        boolean is_initial
        boolean is_terminal
    }
    STAGE_TRANSITION {
        uuid id PK
        uuid job_id FK
        uuid from_stage_id FK
        uuid to_stage_id FK
        string transition_kind
        boolean reason_required
    }
    APPLICATION {
        uuid id PK
        uuid applicant_id FK
        uuid job_id FK
        uuid current_stage_id FK
        int version
        datetime submitted_at
        string resume_file
        string resume_url
        json role_answers
    }
    APPLICATION_STAGE_HISTORY {
        uuid id PK
        uuid application_id FK
        uuid from_stage_id FK
        uuid to_stage_id FK
        string actor_key
        datetime changed_at
    }
    APPLICATION_NOTE {
        uuid id PK
        uuid application_id FK
        string body
        string actor_key
        datetime created_at
    }
```

## Alternative evaluations

### Applicant identity

- **Email-only normalized identity (recommended):** Simple, explainable, and compatible with the supplied fields. Phone is a duplicate hint, not an identity key.
- **Composite email/phone identity:** Rejects more duplicates but incorrectly merges shared phones and blocks legitimate corrections.
- **No identity table:** Simpler initially but loses the required distinction between a person and multiple applications and makes repeat applications harder to reason about.

### Repeat applications

- **Allow them (recommended):** An application represents a submission event and keeps its own content/snapshots.
- **Unique applicant/job:** Prevents duplicates but silently imposes a business policy the brief did not provide.
- **Upsert one application:** Destroys prior submission context and weakens auditability.

### Resume source

- **Two nullable fields with an exactly-one service invariant (recommended):** Supports both the written file contract and observed URL form with no additional entity.
- **Single polymorphic text field:** Loses file metadata and makes validation/storage behavior ambiguous.
- **Separate Resume entity:** More extensible for versioning, but unnecessary for one active submission source in this take-home.

### Stage transitions

- **Explicit StageTransition rows (recommended):** Handles different jobs, skips, rejection, backwards paths, and reopening while making backend validation obvious.
- **Sort-order-only transitions:** Easy to implement but cannot represent exceptions safely.
- **Hardcoded Python enum per job:** Readable for a prototype but not data-driven and difficult to evolve without code changes.

### Role-specific answers

- **Validated JSON object with stable keys (recommended):** Keeps core schema stable, preserves the observed open answers, and avoids building a generic form engine.
- **Nullable explicit columns:** Very readable for one job but causes schema churn as job questions change and mixes role-specific concerns into the core table.
- **JobQuestion/ApplicationAnswer entities:** Most flexible and queryable, but overbuilt for the small fixed set of fictional roles and risks drifting into a dynamic form platform.

## Recommended seed policies

1. Each Job has exactly one active initial stage.
2. Ingestion creates the application in that stage and writes an `initial` history row in the same transaction.
3. No skip, backward, rejection, withdrawal, or reopen is permitted unless an enabled StageTransition row exists.
4. Reject, backward, reopen, and withdrawal transitions require a non-blank reason in the seed configuration.
5. Reopening is an explicit transition from a terminal stage to a named active stage; it is not a global boolean.
6. Current-stage update and history insert are atomic and guarded by the application version.
7. Applications and history are retained; jobs/stages are deactivated rather than deleted.
