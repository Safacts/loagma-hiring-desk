# Loagma Project Agent Instructions

This file complements the global instructions at `C:\agents\AGENTS.md`; it does not replace or modify the global agent system.

## Project identity

- Project: Loagma Hiring Desk
- Root checkout: `C:\loagma`
- Active implementation worktree: use an isolated worktree for every milestone, then merge only reviewed commits into root `main`.
- Primary role in this session: Dex, backup orchestrator acting as implementation engineer.

## Scope and safety

- Work only on this Loagma repository for this assignment.
- Never access, modify, scrape, or integrate with Loagma production systems.
- Never commit credentials, real applicant information, external service tokens, private central memory, or machine-specific configuration.
- Do not submit the assignment, publish a new repository, deploy, or mutate external systems without explicit owner approval.
- Preserve existing files if the project is reused; do not delete unrelated work.

## Milestone discipline

- Milestone 01 documentation, environment review, schema proposal, and health endpoint are complete.
- Milestone 02 backend models, migrations, seed command, APIs, services, and manual verification are complete in the active milestone worktree.
- Milestone 03 recruiter frontend/API integration and Milestone 04 local Docker/native execution are implemented in the current milestone worktree. Independent review and final submission remain pending.
- Keep Docker Compose limited to the app and PostgreSQL services, and keep native mode SQLite/local-media-only. Do not add deployment, authentication, or optional features without approval.
- Record assumptions incrementally in `ASSUMPTIONS.md` and distinguish implemented, manually verified, and unverified behavior.

## Code conventions

- Prefer explicit typed schemas and small modules.
- Keep business rules out of frontend-only validation.
- Keep workflow and ingestion rules in `backend/recruitment/services.py`.
- Use timezone-aware datetimes and transaction boundaries for state changes.
- Keep SQLite and PostgreSQL behavior differences documented.
- Use the hardcoded demonstration actor only; do not add authentication in this take-home.
- Do not add a formal automated test suite; use manual HTTP, management-command, shell, and database checks as required by the assignment.
