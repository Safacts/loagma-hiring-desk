# Loagma Hiring Desk

A focused local hiring administration system for the Loagma Founding Engineer take-home assignment.

> This repository is a local demonstration. It is not connected to Loagma production, is not secure for public deployment, and must not receive real applicant information.

## Current status

Milestone 01 establishes the requirements, assumptions, relational data model proposal, and a minimal Django + Django Ninja backend health API. Domain models, migrations, frontend workflows, Docker packaging, and full native bootstrap are intentionally deferred until the data model is reviewed.

## Planned workflows

1. Discover and review applications with search, filters, pagination, resume access, and role-specific answers.
2. Progress applications through job-specific, data-driven hiring stages with validated atomic history.
3. Add application-specific internal notes and review activity.

A local ingestion API and idempotent fictional seed data will support the reviewer experience.

## Repository layout

```text
backend/           Django project and recruitment app
frontend/          React/Vite application (deferred in Milestone 01)
docs/              architecture, data model, and progress notes
bootstrap.py       native setup entrypoint (planned with the frontend milestone)
pyproject.toml     locked Python project metadata
docker-compose.yml planned Docker execution mode
```

## Prerequisites

Target prerequisites are Python 3.12, uv, Bun, Node.js build tooling as required by the chosen Vite plugins, and Docker Compose for the container mode. As of 04-12-2026, Git, Node.js, uv-managed Python 3.12.13, Bun 1.4.5, Docker Desktop 4.101.0, Docker Engine 29.10.1, and Docker Compose v5.8.1 are available. Bun/Vite execution and a `hello-world` container were smoke-verified. The full project frontend and Docker Compose stack remain unimplemented and unverified until later milestones.

## Intended commands

### Docker mode (planned)

```powershell
docker compose up --build
```

### Native mode (planned)

```powershell
uv run bootstrap.py
```

Individual backend commands will be documented after domain initialization. Do not treat these target commands as verified in Milestone 01.

## Design direction

The backend is a modular Django monolith with Django Ninja REST APIs, Django ORM transactions, SQLite as the native fallback, and PostgreSQL in Docker. The frontend will be a separate React/TypeScript/Vite application built into static assets and served alongside Django in evaluator mode. See `docs/architecture.md`, `docs/data-model.md`, and `ASSUMPTIONS.md`.

## Review boundary

No production credentials, public submission, remote GitHub repository, deployment, or real applicant data is included. A reviewer should inspect the proposed model and assumptions before the next milestone implements domain tables and APIs.
