# Loagma Hiring Desk — Database Schema & ER Diagram

Source: [`backend/recruitment/models.py`](../backend/recruitment/models.py)

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    APPLICANT {
        uuid id PK
        varchar(200) full_name
        varchar(320) email
        varchar(320) email_normalized UK
        varchar(40) phone
        varchar(16) phone_normalized "indexed"
        timestamptz created_at
        timestamptz updated_at
    }

    JOB {
        uuid id PK
        varchar(120) slug UK
        varchar(200) title
        text description
        bool is_active "indexed w/ title"
        timestamptz created_at
        timestamptz updated_at
    }

    HIRING_STAGE {
        uuid id PK
        uuid job_id FK "PROTECT"
        varchar(80) code "UK w/ job_id"
        varchar(120) name
        uint sort_order
        bool is_initial
        bool is_terminal
        varchar(20) terminal_outcome "nullable"
        bool is_active
    }

    STAGE_TRANSITION {
        uuid id PK
        uuid job_id FK "PROTECT"
        uuid from_stage_id FK "PROTECT, UK w/ to_stage_id"
        uuid to_stage_id FK "PROTECT"
        varchar(20) transition_kind
        bool reason_required
        bool is_enabled
        varchar(120) label
    }

    APPLICATION {
        uuid id PK
        uuid applicant_id FK "PROTECT"
        uuid job_id FK "PROTECT"
        uuid current_stage_id FK "PROTECT"
        uint stage_version "default 1, >= 1"
        timestamptz submitted_at "indexed"
        timestamptz updated_at
        varchar(200) submitted_name
        varchar(320) submitted_email
        varchar(40) submitted_phone
        varchar(16) submitted_phone_normalized
        varchar(160) current_city
        varchar(120) experience_text
        varchar(500) linkedin_url "nullable"
        file resume_file "nullable"
        varchar(500) resume_url "nullable"
        text cover_letter "max 10000"
        jsonb project_links "default []"
        jsonb role_answers "default {}"
        smallint answer_schema_version "default 1"
        varchar(40) profile
        varchar(20) source
    }

    APPLICATION_STAGE_HISTORY {
        uuid id PK
        uuid application_id FK "PROTECT"
        uuid from_stage_id FK "PROTECT, nullable"
        uuid to_stage_id FK "PROTECT"
        varchar(120) from_stage_name_snapshot
        varchar(120) to_stage_name_snapshot
        varchar(20) transition_kind
        text reason "max 2000"
        varchar(80) actor_key
        varchar(160) actor_display_name
        timestamptz changed_at
    }

    APPLICATION_NOTE {
        uuid id PK
        uuid application_id FK "PROTECT"
        text body "max 4000, non-empty"
        varchar(80) actor_key
        varchar(160) actor_display_name
        timestamptz created_at
    }

    APPLICANT ||--o{ APPLICATION : "submits"
    JOB ||--o{ HIRING_STAGE : "defines"
    JOB ||--o{ STAGE_TRANSITION : "configures"
    JOB ||--o{ APPLICATION : "receives"
    HIRING_STAGE ||--o{ STAGE_TRANSITION : "from_stage"
    HIRING_STAGE ||--o{ STAGE_TRANSITION : "to_stage"
    HIRING_STAGE ||--o{ APPLICATION : "current_stage"
    APPLICATION ||--o{ APPLICATION_STAGE_HISTORY : "logs"
    HIRING_STAGE |o--o{ APPLICATION_STAGE_HISTORY : "history_from"
    HIRING_STAGE ||--o{ APPLICATION_STAGE_HISTORY : "history_to"
    APPLICATION ||--o{ APPLICATION_NOTE : "has"
```

## 2. Hiring Workflow State Diagram (Conceptual)

```mermaid
flowchart LR
    I["Initial Stage (is_initial=true)"] -->|forward| M["Intermediate Stages"]
    M -->|forward| T["Terminal: hired / rejected / withdrawn"]
    M -->|backward| I
    M -->|reject / withdraw| T
    T -->|reopen| M
```

## 3. Enums & Key Constraints

| Table | Key Constraints / Rules |
|---|---|
| `Applicant` | Unique `email_normalized`; index on `phone_normalized` |
| `Job` | Unique `slug`; composite index `(is_active, title)` |
| `HiringStage` | Unique `(job, code)`; partial unique **one active initial stage per job**; initial must be active & non-terminal; `terminal_outcome` consistent with `is_terminal` |
| `StageTransition` | Unique `(from_stage, to_stage)`; **no self-loop** (`from_stage_id != to_stage_id`) |
| `Application` | `stage_version >= 1` (optimistic locking); **XOR resume source** (either `resume_file` OR `resume_url`); composite index `(job, current_stage, -submitted_at)` |
| `ApplicationStageHistory` | `to_stage_name_snapshot != ''`; `initial` events require `from_stage IS NULL`, all others require `from_stage IS NOT NULL` |
| `ApplicationNote` | `body != ''`; composite index `(application, created_at)` |

> **All foreign keys use `on_delete=PROTECT`** so historical applications, stages, transitions, and audit logs cannot be accidentally cascade-deleted.

## 4. Choice Values
- `TerminalOutcome`: `hired`, `rejected`, `withdrawn`
- `TransitionKind`: `forward`, `backward`, `reject`, `reopen`, `withdraw`
- `HistoryEventKind`: `initial` + all `TransitionKind` values
- `ApplicationProfile`: `generic`, `founding_engineer_form`
- `ApplicationSource`: `local_api`, `seed`
