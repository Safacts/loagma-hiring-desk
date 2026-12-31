# Loagma Hiring Desk — Visual Flow & Architecture Diagrams

Companion to [`DB_SCHEMA.md`](./DB_SCHEMA.md). Open with `Ctrl+Shift+V` in VS Code to preview all Mermaid diagrams.

---

## 1. High-Level System Architecture

```mermaid
flowchart LR
    Browser["Reviewer Browser<br/>(React + TypeScript SPA)"] -->|"HTTP :8000<br/>(127.0.0.1 only)"| App["Django + Django Ninja<br/>(WhiteNoise static + SPA fallback)"]
    App -->|"/api/*"| API["REST API Layer<br/>(backend/recruitment/api.py)"]
    App -->|"/applications, /pipeline,<br/>/favicon.svg"| SPA["Built Vite SPA<br/>(backend/config/frontend.py)"]
    API --> Svc["Service Layer<br/>(backend/recruitment/services.py)"]
    Svc --> ORM["Django ORM<br/>(models.py)"]
    ORM --> DB[("PostgreSQL 17<br/>(Docker volume: postgres_data)<br/>or SQLite (native)")]
    Svc --> Media[("Resume Files<br/>(Docker volume: resume_media)")]
```

---

## 2. Application Submission Flow (Concurrency-Safe)

```mermaid
sequenceDiagram
    actor C as Client / API
    participant API as POST /api/applications
    participant Svc as services.py
    participant DB as PostgreSQL

    C->>API: Submit candidate form (JSON or multipart)
    API->>Svc: Validate fields & phone (7–15 digits)
    alt Invalid phone (e.g. 40 digits)
        Svc-->>API: 422 invalid_phone (no DB writes)
    end
    Svc->>Svc: Normalize email & phone (+digits, max 16 chars)
    Svc->>Svc: Validate XOR resume (PDF file OR HTTPS URL)
    Svc->>DB: BEGIN TRANSACTION
    Svc->>DB: get_or_create Applicant by email_normalized
    Note right of DB: Internal savepoint handles simultaneous same-email submits (201 + 201 -> 1 Applicant, 2 Applications)
    Svc->>DB: Insert Application (snapshot name/email/phone, stage_version=1)
    Svc->>DB: Insert ApplicationStageHistory (kind=initial, from_stage=NULL)
    Svc->>DB: COMMIT
    Svc-->>API: 201 Created
```

---

## 3. Stage Transition & Optimistic Locking Flow

```mermaid
sequenceDiagram
    actor U as Recruiter (UI)
    participant API as PATCH /api/applications/{id}/stage
    participant Svc as transition_application()
    participant DB as PostgreSQL

    U->>API: target_stage_id, expected_stage_id, expected_version, reason
    API->>Svc: Validate UUID format (422 if malformed)
    Svc->>DB: SELECT FOR UPDATE Application by id
    alt Application not found
        Svc-->>API: 404 not_found
    end
    alt current_stage != expected_stage OR stage_version != expected_version
        Svc-->>API: 409 stale_workflow_state (competing update won)
    end
    Svc->>DB: Check StageTransition exists, is_enabled, dest is_active
    alt Disabled / inactive / self-loop / wrong job
        Svc-->>API: 422 transition_not_permitted / destination_stage_inactive
    end
    alt reason_required == true AND reason is blank
        Svc-->>API: 422 reason_required
    end
    Svc->>DB: UPDATE Application (current_stage, stage_version += 1)
    Svc->>DB: INSERT ApplicationStageHistory (snapshot stage names + actor)
    Svc-->>API: 200 OK (new stage, incremented version, allowed_transitions)
```

---

## 4. Pipeline Stage Lifecycle

```mermaid
flowchart LR
    A["Applied<br/>(is_initial=true)"] -->|forward| S["Screening"]
    S -->|forward| T["Technical Call"]
    T -->|forward| TH["Take-home Assessment"]
    TH -->|forward| O["Offer"]
    O -->|forward| H["Hired (terminal)"]

    T -.->|"backward (reason)"| S
    S -.->|"reject (reason)"| R["Rejected (terminal)"]
    T -.->|"reject (reason)"| R
    TH -.->|"reject (reason)"| R
    S -.->|"withdraw (reason)"| W["Withdrawn (terminal)"]
    R -.->|"reopen (reason)"| S
```

> **Note:** Exact stage names and transitions are DB-driven (`HiringStage` + `StageTransition`), and `allowed_transitions` in the API reuses the exact same `_validate_transition` + `transition_requires_reason` logic used on `PATCH`.

---

## 5. Search, Historical Phone Matching & Pagination Flow

```mermaid
flowchart TD
    Q["User searches in ApplicationsPage<br/>(name / email / phone / job / stage)"] --> Norm["Normalize phone digits if applicable<br/>(e.g. '90000 00001' -> '9000000001')"]
    Norm --> Match["Query Application snapshots<br/>(submitted_name, submitted_email,<br/>submitted_phone_normalized)"]
    Match --> Clamp["Backend clamps out-of-range page<br/>(e.g. page=99 -> last valid page)"]
    Clamp --> UI["UI renders backend effectivePage<br/>(ignores placeholder page-1 during fetch)"]
```

---

## 6. Controlled Resume Download Flow

```mermaid
flowchart LR
    Req["GET /api/applications/{id}/resume"] --> Check{"Application has<br/>resume_file?"}
    Check -->|"Yes (PDF upload)"| Stream["Stream file with headers:<br/>Content-Type: application/pdf<br/>Content-Disposition: attachment<br/>X-Content-Type-Options: nosniff"]
    Check -->|"No (external URL)"| Link["UI opens resume_url<br/>(HTTPS link)"]
```

---

## 7. Container Startup & Persistence Flow

```mermaid
flowchart TD
    Start["docker compose up -d"] --> DB["loagma-db-1 starts<br/>(PostgreSQL 17, postgres_data volume)"]
    DB --> Health["Wait until DB healthcheck passes"]
    Health --> Entry["loagma-app-1 runs docker/entrypoint.sh"]
    Entry --> Mig["python manage.py migrate"]
    Mig --> Seed["python manage.py seed_demo<br/>(idempotent: preserves existing 33+ records)"]
    Seed --> Serve["Start Django server on 0.0.0.0:8000<br/>(published to 127.0.0.1:8000 only)"]
```
