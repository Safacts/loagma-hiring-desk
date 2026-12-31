# Loagma Hiring Desk — API Visual Diagrams

Companion to [`api.md`](./api.md), [`DB_SCHEMA.md`](./DB_SCHEMA.md), and [`FLOW_DIAGRAMS.md`](./FLOW_DIAGRAMS.md). Open with `Ctrl+Shift+V` in VS Code to preview.

---

## 1. Complete API Route Map

```mermaid
flowchart LR
    Base["/api"] --> Health["GET /health"]
    Base --> Jobs["GET /jobs"]
    Jobs --> Stages["GET /jobs/{job_id}/stages"]

    Base --> Apps["Applications"]
    Apps --> List["GET /applications<br/>(search, filter, sort, page)"]
    Apps --> Create["POST /applications<br/>(JSON + resume_url)"]
    Apps --> Upload["POST /applications/upload<br/>(multipart PDF <= 5 MiB)"]
    Apps --> Detail["GET /applications/{id}"]
    Apps --> Move["PATCH /applications/{id}/stage<br/>(optimistic lock)"]
    Apps --> Hist["GET /applications/{id}/history"]
    Apps --> Notes["GET / POST /applications/{id}/notes"]
    Apps --> Act["GET /applications/{id}/activity"]
    Apps --> Resume["GET /applications/{id}/resume"]
```

---

## 2. Error Response Contract

```mermaid
flowchart TD
    Req["Incoming /api Request"] --> Auth["UUID / Schema Validation<br/>(Django Ninja)"]
    Auth -->|"Malformed UUID / bad JSON"| E422N["422 Unprocessable<br/>Ninja detail array"]
    Auth -->|"Valid shape"| Domain["Domain Service<br/>(services.py)"]
    Domain -->|"Missing UUID"| E404["404 not_found<br/>{error: {code, message}}"]
    Domain -->|"Stale stage/version"| E409["409 stale_workflow_state<br/>{error: {code, message}}"]
    Domain -->|"Bad phone / transition / resume"| E422["422 Domain Error<br/>{error: {code, message}}"]
    Domain -->|"SQLite busy/locked"| E503["503 database_temporarily_busy"]
    Domain -->|"Success"| OK["200 OK / 201 Created"]
```

---

## 3. Application Ingestion Paths (JSON vs Multipart PDF)

```mermaid
flowchart TD
    Start["Candidate Submission"] --> Mode{"Endpoint"}
    Mode -->|"POST /api/applications"| Json["JSON Body<br/>(requires HTTPS resume_url)"]
    Mode -->|"POST /api/applications/upload"| Multi["multipart/form-data<br/>(requires .pdf <= 5 MiB, %PDF-)"]
    Json --> Phone["Validate Phone<br/>7–15 digits -> +digits"]
    Multi --> Prof{"profile == founding_engineer_form?"}
    Prof -->|"Yes"| Reject["422 Rejected<br/>(external URL required)"]
    Prof -->|"No"| Phone
    Phone -->|"Invalid"| E422["422 invalid_phone"]
    Phone -->|"Valid"| Save["Atomic Tx: get_or_create Applicant<br/>+ Application (v1) + initial History"]
    Save --> Done["201 Created"]
```

---

## 4. Stage Mutation & Allowed Transitions

```mermaid
sequenceDiagram
    participant UI as ApplicationDetailPage
    participant API as PATCH /api/applications/{id}/stage
    participant Svc as transition_application
    participant DB as PostgreSQL

    UI->>API: target_stage_id, expected_stage_id, expected_stage_version, reason
    API->>Svc: Execute inside atomic transaction
    Svc->>DB: Lock Application row (SELECT FOR UPDATE)
    alt Missing row
        Svc-->>UI: 404 not_found
    else Stage or version mismatch
        Svc-->>UI: 409 stale_workflow_state
    else Disabled / inactive / missing reason
        Svc-->>UI: 422 domain error
    else Valid transition
        Svc->>DB: Update current_stage + stage_version += 1
        Svc->>DB: Insert ApplicationStageHistory snapshot
        Svc-->>UI: 200 OK + next allowed_transitions
    end
```

---

## 5. History, Notes, Activity & Resume Endpoints

```mermaid
flowchart LR
    App["/api/applications/{id}"] --> H["GET /history<br/>Stage transitions only"]
    App --> N["GET / POST /notes<br/>Recruiter notes only"]
    App --> A["GET /activity<br/>Unified chronological stream<br/>(stage_change | note)"]
    App --> R["GET /resume<br/>PDF attachment (nosniff)<br/>OR external URL JSON"]
```
