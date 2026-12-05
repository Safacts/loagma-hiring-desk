# Loagma Hiring Desk - Implemented Data Model

**Status:** Milestone 05 implementation. This document describes the schema in `backend/recruitment/models.py` and migrations `0001_initial` through `0003_application_submitted_phone_normalized`. Cross-table workflow rules remain service validations because ordinary foreign keys cannot compare two unrelated foreign-key owners.

## Design summary

The model separates a likely person (`Applicant`) from a submission (`Application`). One applicant can submit multiple applications to one or more jobs. Each application keeps immutable submission snapshots, its own resume and role answers, and its current job-owned hiring stage. Jobs own stages and an explicit transition graph. Stage history is append-only and keeps stage-name snapshots so later display-name edits do not rewrite historical meaning. Notes are application-specific and append-only.

`StageTransition` is justified here instead of an ordered-stage-only model. Ordering is useful for display and validating a normal forward/backward direction, but it cannot safely represent different job pipelines, rejection, withdrawal, reopening, reason requirements, or selectively disabled paths. The table is a small inspectable graph, not a generic workflow designer.

## Entity and field tables

### Applicant

**Purpose:** Likely applicant identity shared by applications.

| Column | Type | Required/default | Constraints and meaning |
|---|---|---|---|
| `id` | UUID PK | yes / `uuid4` | Stable generated identity. |
| `full_name` | varchar(200) | yes | Current display value. |
| `email` | varchar(320) | yes | Current display value; Django EmailField validation. |
| `email_normalized` | varchar(320) | yes | Trimmed and case-folded; unique identity key. |
| `phone` | varchar(40) | yes | Current display value. |
| `phone_normalized` | varchar(16) | yes | Current identity phone normalized to `+` plus 7-15 digits; not unique. |
| `created_at` | timestamptz/datetime | yes / server | Timezone-aware. |
| `updated_at` | timestamptz/datetime | yes / server | Timezone-aware auto-update. |

Indexes: unique index on `email_normalized`; `phone_normalized` index; Django foreign-key indexes are automatic where applicable. Deletion: `PROTECT` from applications. Business rule: later submissions may update current display fields, never past application snapshots. Database uniqueness protects concurrent identity creation; Django's `get_or_create` internal savepoint handles the normalized-email race without masking unrelated integrity failures.

### Job

**Purpose:** Position receiving applications.

| Column | Type | Required/default | Constraints and meaning |
|---|---|---|---|
| `id` | UUID PK | yes / `uuid4` | Stable generated identity. |
| `slug` | varchar(120) | yes | Unique stable ingestion/filter key. |
| `title` | varchar(200) | yes | Display title. |
| `description` | text | no / empty | Local internal description. |
| `is_active` | boolean | yes / true | Inactive jobs reject new applications. |
| `created_at` | timestamptz/datetime | yes / server | Timezone-aware. |
| `updated_at` | timestamptz/datetime | yes / server | Timezone-aware auto-update. |

Indexes: unique `slug`; `(is_active, title)` for active job listing. Deletion: `PROTECT` after stages, transitions, or applications reference the job. No mutation API is exposed in this milestone.

### HiringStage

**Purpose:** Job-owned stage configuration and display ordering.

| Column | Type | Required/default | Constraints and meaning |
|---|---|---|---|
| `id` | UUID PK | yes / `uuid4` | Stable stage reference. |
| `job_id` | UUID FK Job | yes | `PROTECT`; ownership boundary. |
| `code` | varchar(80) | yes | Unique within job; stable configuration key. |
| `name` | varchar(120) | yes | Recruiter-facing display name. |
| `sort_order` | positive integer | yes | Display/direction hint, not permission by itself. |
| `is_initial` | boolean | yes / false | Active initial candidate placement stage. |
| `is_terminal` | boolean | yes / false | Terminal display/outcome marker. |
| `terminal_outcome` | varchar(20), nullable | no / NULL | `hired`, `rejected`, `withdrawn`, or NULL. |
| `is_active` | boolean | yes / true | Deactivation preserves history. |

Constraints:

- unique `(job_id, code)`;
- conditional unique `(job_id)` where `is_initial=true AND is_active=true`, enforcing at most one active initial stage per job;
- `is_initial=true` requires `is_active=true`;
- `is_initial=true` requires `is_terminal=false`;
- terminal stages require non-null `terminal_outcome`;
- non-terminal stages require null `terminal_outcome`;
- non-null outcomes must be one of the three `TerminalOutcome` values.

The service additionally requires exactly one active, non-terminal initial stage before ingestion. This is a cross-row rule and cannot be expressed by the row-local checks. `PROTECT` is used from jobs, applications, transitions, and history so historical stage references remain valid. Renaming or deactivating a stage does not rewrite history snapshots.

### StageTransition

**Purpose:** Explicit permitted graph edge owned by one job.

| Column | Type | Required/default | Constraints and meaning |
|---|---|---|---|
| `id` | UUID PK | yes / `uuid4` | Stable transition reference. |
| `job_id` | UUID FK Job | yes | `PROTECT`; scoped transition owner. |
| `from_stage_id` | UUID FK HiringStage | yes | `PROTECT`; source stage. |
| `to_stage_id` | UUID FK HiringStage | yes | `PROTECT`; destination stage. |
| `transition_kind` | varchar(20) | yes | `forward`, `backward`, `reject`, `reopen`, `withdraw`. |
| `reason_required` | boolean | yes / false | Configuration-level reason requirement. |
| `is_enabled` | boolean | yes / true | Disable path without deleting history/configuration. |
| `label` | varchar(120) | no / empty | UI explanation. |

Constraints: unique `(from_stage_id, to_stage_id)`; source and destination cannot be the same stage. Ordinary foreign keys cannot enforce that `job_id`, `from_stage.job_id`, and `to_stage.job_id` match, so the service enforces cross-job ownership before mutation. Service policy also validates kind/outcome/direction, destination activity, and reason. There is no unrestricted pipeline editing endpoint.

### Application

**Purpose:** One submission by an applicant for one job.

| Column | Type | Required/default | Constraints and meaning |
|---|---|---|---|
| `id` | UUID PK | yes / `uuid4` | Stable submission identity. |
| `applicant_id` | UUID FK Applicant | yes | `PROTECT`. |
| `job_id` | UUID FK Job | yes | `PROTECT`; target job. |
| `current_stage_id` | UUID FK HiringStage | yes | `PROTECT`; must belong to job by service validation. |
| `stage_version` | positive integer | yes / 1 | Hiring-stage optimistic concurrency version only. |
| `submitted_at` | timestamptz/datetime | yes / `timezone.now` | Server timestamp unless seed supplies deterministic fictional time. |
| `updated_at` | timestamptz/datetime | yes / auto-update | Application row update timestamp. |
| `submitted_name` | varchar(200) | yes | Original submission snapshot. |
| `submitted_email` | varchar(320) | yes | Original submission snapshot. |
| `submitted_phone` | varchar(40) | yes | Original submission snapshot. |
| `submitted_phone_normalized` | varchar(16) | yes | Search-only snapshot: `+` plus 7-15 digits derived from the submitted phone; raw display value remains unchanged. |
| `current_city` | varchar(160) | no / empty | Observed form field; required only by Founding profile. |
| `experience_text` | varchar(120) | no / empty | Free text such as `2.5 years`, `6 months`, `Fresher`; not numeric-filtered. |
| `linkedin_url` | varchar(500), nullable | no / NULL | Optional HTTPS URL. |
| `resume_file` | Django FileField path, nullable/empty | no | Local PDF source; generated `media/resumes/<uuid>.pdf` path. |
| `resume_url` | varchar(500), nullable | no / NULL | External HTTPS source; never fetched. |
| `cover_letter` | text | no / empty | Optional written-brief field, max 10,000 characters. |
| `project_links` | JSON array | no / callable `list` | Bounded HTTPS URL strings, max 20. |
| `role_answers` | JSON object | no / callable `dict` | Validated stable role keys; unknown keys rejected. |
| `answer_schema_version` | positive small integer | yes / 1 | Explicit answer-schema version. |
| `profile` | varchar(40) | yes / `generic` | `generic` or `founding_engineer_form`. |
| `source` | varchar(20) | yes / `local_api` | `local_api` or `seed`. |

Database constraints: `stage_version >= 1`; exactly one resume source. The verified Django FileField representation for an absent file is an empty string (or NULL in direct database representations), so the check permits `(resume_file IS NULL OR resume_file='')` only in the external-URL branch. The upload branch requires a non-empty file path and a NULL URL. The service rejects neither/both before persistence and validates HTTPS, PDF extension, max 5 MiB, and basic `%PDF-` signature. This is not malware scanning.

Indexes: `(job_id, current_stage_id, submitted_at DESC)` for list filters/order; `submitted_at DESC` for default ordering. Foreign-key indexes are supplied by Django. Phone search uses portable `icontains` against the normalized submitted snapshot only for phone-like queries; no claim is made that a B-tree index accelerates arbitrary substring search. Deletion: `PROTECT` from Applicant, Job, HiringStage, and history/notes; no application-delete API.

Business invariants not expressible by ordinary foreign keys: job active at ingestion; current stage belongs to job; source and destination stages belong to transition job; stage history stages belong to application job; profile/job requirements; role-answer keys; exact-one active initial stage; stage-version update/history atomicity.

Phone policy: the original submitted representation is preserved in `submitted_phone` and the applicant's current display value remains separate. Service validation removes non-digits and requires 7-15 digits, then stores `+` plus those digits in both normalized fields. This is a bounded formatting-normalization rule, not full international phone-number validation. Phone-like list searches normalize the query digits and match `Application.submitted_phone_normalized`, so formatted, unformatted, country-code, partial, and reapplication-specific values remain searchable without relying on the applicant's current phone.

### ApplicationStageHistory

**Purpose:** Immutable initial-placement and accepted-transition audit records.

| Column | Type | Required/default | Constraints and meaning |
|---|---|---|---|
| `id` | UUID PK | yes / `uuid4` | Stable event identity. |
| `application_id` | UUID FK Application | yes | `PROTECT`; historical record retained. |
| `from_stage_id` | UUID FK HiringStage, nullable | no / NULL | NULL only for initial placement; `PROTECT`. |
| `to_stage_id` | UUID FK HiringStage | yes | `PROTECT`; destination at event time. |
| `from_stage_name_snapshot` | varchar(120) | yes / empty for initial | Original source display name. |
| `to_stage_name_snapshot` | varchar(120) | yes | Original destination display name. |
| `transition_kind` | varchar(20) | yes | `initial` or a configured transition kind. |
| `reason` | text | no / empty | Max 2,000; policy-required for selected kinds. |
| `actor_key` | varchar(80) | yes | Server-generated `demo-admin`. |
| `actor_display_name` | varchar(160) | yes | Server-generated `Demo Recruiter`. |
| `changed_at` | timestamptz/datetime | yes / `timezone.now` | Server timestamp; seed may use deterministic time. |

Constraints: destination snapshot non-empty; initial events require NULL source FK and empty source snapshot; non-initial events require a source FK and non-empty source snapshot. Cross-job stage ownership and application-current-stage consistency are service rules. Index `(application_id, changed_at)`. `PROTECT` preserves referenced stages and history.

### ApplicationNote

**Purpose:** Application-specific internal recruiter feedback.

| Column | Type | Required/default | Constraints and meaning |
|---|---|---|---|
| `id` | UUID PK | yes / `uuid4` | Stable note identity. |
| `application_id` | UUID FK Application | yes | `PROTECT`. |
| `body` | text | yes | Trimmed, non-empty, max 4,000 characters. |
| `actor_key` | varchar(80) | yes | Server-generated `demo-admin`. |
| `actor_display_name` | varchar(160) | yes | Server-generated `Demo Recruiter`. |
| `created_at` | timestamptz/datetime | yes / `timezone.now` | Timezone-aware append timestamp. |

Constraint: body is not the empty string. Index `(application_id, created_at)`. Notes are append-only and do not increment `stage_version`.

## Relationships and ER diagram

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
    HIRING_STAGE ||--o{ APPLICATION_STAGE_HISTORY : from
    HIRING_STAGE ||--o{ APPLICATION_STAGE_HISTORY : to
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
        string name
        int sort_order
        boolean is_initial
        boolean is_terminal
        string terminal_outcome
        boolean is_active
    }
    STAGE_TRANSITION {
        uuid id PK
        uuid job_id FK
        uuid from_stage_id FK
        uuid to_stage_id FK
        string transition_kind
        boolean reason_required
        boolean is_enabled
    }
    APPLICATION {
        uuid id PK
        uuid applicant_id FK
        uuid job_id FK
        uuid current_stage_id FK
        int stage_version
        datetime submitted_at
        string submitted_phone
        string submitted_phone_normalized
        string experience_text
        string resume_file
        string resume_url
        json project_links
        json role_answers
        string profile
    }
    APPLICATION_STAGE_HISTORY {
        uuid id PK
        uuid application_id FK
        uuid from_stage_id FK
        uuid to_stage_id FK
        string from_stage_name_snapshot
        string to_stage_name_snapshot
        string transition_kind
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

- **Normalized email (implemented):** Simple and explainable; phone is a non-unique hint.
- **Email plus phone:** Could reject legitimate contact corrections and shared phones.
- **No Applicant table:** Loses the identity/submission distinction and weakens reapplication reasoning.

### Resume source

- **Two nullable fields plus service XOR (implemented):** Represents both the written file and observed URL without another entity.
- **Polymorphic text:** Loses file metadata and storage semantics.
- **Separate Resume entity:** Useful for versioning, but unnecessary for this single-source-per-application scope.

### Role answers

- **Validated JSON (implemented):** Simple, preserves open answers, rejects unknown keys, and avoids a generic form platform.
- **Explicit nullable columns:** Very readable for one role but causes schema churn.
- **JobQuestion/ApplicationAnswer tables:** Flexible but overbuilt for fixed local profiles.

### Stage transitions

- **Explicit graph rows (implemented):** Makes permitted movement, reasons, terminal outcomes, backtracking, reopening, and different jobs inspectable.
- **Ordered stages only:** Cannot represent exceptions safely.
- **Hardcoded per-job enums:** Readable initially, but not data-driven and harder to change.

## Transaction and concurrency rules

Ingestion validates profile, resume source, job, and initial-stage configuration; writes any local file, then creates Applicant, Application, and initial history inside one `transaction.atomic()` block. If persistence fails, the newly written file is deleted. Abrupt process termination can still leave an orphan.

Stage mutation validates the client-supplied expected stage/version, finds an enabled transition owned by the application job, checks reason and policy, then performs a conditional update on both current stage and `stage_version` followed by history insertion inside the same atomic block. A zero-row update returns 409 and no history is committed. SQLite lock/busy errors return a recoverable 503; they are not treated as stale state.

## PostgreSQL and SQLite compatibility

The same migrations were applied to SQLite and a disposable PostgreSQL 17 Alpine container. UUIDs are Django UUID fields, JSON uses Django JSONField, and constraints use Django ORM expressions supported by both targets. The conditional initial-stage unique constraint and resume-source check were manually exercised on both databases through migration/seed and SQLite constraint checks. PostgreSQL provides stronger concurrent row-lock behavior; SQLite serializes writes more coarsely. No PostgreSQL-only extension, generated column, or array type is required.
