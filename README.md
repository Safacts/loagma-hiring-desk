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

Target prerequisites are Python 3.12, uv, Bun, Node.js build tooling as required by the chosen Vite plugins, and Docker Compose for the container mode. The current workstation was inspected on 04-12-2026: Git and Node.js are available; the standalone `python` command reports 3.14.3, while uv 0.12.0 resolves a managed CPython 3.12.13 for this project. Bun and Docker Compose are unavailable. The user-scoped uv package was already present in its Scripts directory; no system-wide tooling was installed.

The backend target Python version is verified through uv. The frontend and Docker setup remain unverified until Bun and Docker Compose are available.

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
