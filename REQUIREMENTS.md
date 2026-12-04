# Loagma Hiring Desk - Requirements

**Status:** Milestone 01 baseline. Scope is authoritative for this take-home unless explicitly revised by the engineering owner.

## Product context

Loagma is a B2B wholesale grocery delivery marketplace. The take-home is an internal hiring administration system behind an existing careers application form. It is a local demonstration only; it must not access or modify Loagma production systems.

Official submission deadline: **07-12-2026**
Internal target: **06-12-2026**

## Minimum application contract

The written brief describes an incoming application with:

- Name
- Email
- Phone
- Resume file
- Optional cover letter
- Job applied to

The currently observed Founding Engineer form additionally captures:

- Current city
- Years of experience
- Optional LinkedIn URL
- Required resume Google Docs URL
- One project/app link per line
- Answer to the hardest production problem question
- Answer to why the candidate should be hired

The implementation supports both shapes without rebuilding the public careers website. Uploaded resumes and validated external resume URLs are both supported. Role-specific answers are preserved without making every job require Founding Engineer questions.

## Core workflows

### 1. Application discovery and review

An administrator can list and inspect applications, search by candidate name/email/phone, filter by job/current stage, sort by submission date, paginate results, inspect common and role-specific fields, and access resume sources, cover letters, project links, and answers. Loading, empty, and error states are required in the frontend.

### 2. Hiring progression

An administrator can see the current stage, view permitted job-specific transitions, move an application only through a backend-validated transition, provide a reason when required, and view stage history. Current-stage update and history insertion are one database transaction. The pipeline is data-driven and demonstrates at least two jobs with different stages.

### 3. Hiring context and feedback

An administrator can add and view application-specific internal notes, including author and timestamp, and review chronological activity. A unified timeline may combine notes and stage history if it stays simple.

### Supporting capability: local ingestion

A documented local REST ingestion API accepts the written contract and the observed form shape. Seeded fictional applications can be reviewed without manually creating candidates first.

## Recommended demo jobs

- **Founding Engineer:** Received -> Screening -> Technical Interview -> Final Interview -> Offer -> Hired, with configured rejection and reopening paths.
- **Warehouse Operations Associate:** Received -> Phone Screen -> Onsite Trial -> Offer -> Hired, with configured rejection and reopening paths.

These are fictional local demonstration records.

## Explicit exclusions

Do not build login/signup, authorization, real email delivery, deployment, a complete public careers site, a formal automated test suite, Kubernetes, Redis, Celery, Kafka, microservices, AI screening/ranking, vector databases, external object storage, interview scheduling, generic workflow designers, advanced analytics, or tag management without explicit approval.

Docker is permitted for local execution only.

## Technical constraints

- Backend: Python 3.12 target, Django LTS-compatible release, Django Ninja, Pydantic schemas, Django ORM, migrations, uv and `uv.lock`.
- Frontend: React, TypeScript strict mode, Vite, Tailwind CSS, Bun lockfile, optional TanStack Query and selective shadcn/ui.
- Database: PostgreSQL in Docker, SQLite native fallback, one migration history.
- Resume storage: Django-managed local media, validated external URLs, safe names, size/type validation, no public exposure, no automatic external downloads.
- Architecture: modular monolith, separate frontend/backend source, REST boundary, Vite proxy in development, compiled frontend served by Django in evaluator mode.
- Runtime: Docker Compose and native `uv run bootstrap.py` are target interfaces. They are only marked verified after being executed successfully.

## Acceptance criteria for this project

- A reviewer can start the local application using a documented supported mode.
- Fictional seed data shows at least two different job pipelines.
- Discovery, progression, and notes workflows work through the API and UI.
- Stage transitions are backend validated, transactional, and historically recorded.
- The discrepancy between the written brief and observed form is visible in `ASSUMPTIONS.md`.
- Documentation accurately distinguishes implemented, manually verified, and unverified functionality.
- No production integration, credentials, real applicant data, or public deployment is included.
