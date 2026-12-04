# Loagma Project Agent Instructions

This file complements the global instructions at `C:\\agents\\AGENTS.md`; it does not replace or modify them.

## Project identity

- Project: Loagma Hiring Desk
- Root checkout: `C:\\loagma`
- Current implementation worktree: use the isolated worktree created for the active milestone, then merge only reviewed commits into the root checkout.
- Primary role in this session: Dex, backup orchestrator acting as implementation engineer.

## Scope and safety

- Work only on this Loagma repository for this assignment.
- Never access, modify, scrape, or integrate with Loagma production systems.
- Never commit credentials, real applicant information, external service tokens, or private agent memory.
- Do not publish a remote repository, submit the assignment, or deploy without explicit owner approval.
- Preserve existing files if the project is reused; do not delete unrelated work.

## Milestone discipline

- Work in bounded milestones and stop for owner review at each milestone.
- Milestone 01 establishes documentation, the proposed relational model, and a minimal Django/Django Ninja backend health endpoint.
- Do not implement domain models, migrations, frontend screens, workflow endpoints, notes endpoints, Docker packaging, or optional enhancements until the data model is reviewed.
- Record assumptions incrementally in `ASSUMPTIONS.md`.
- Mark commands and behavior as verified only after actually running them.

## Code conventions

- Prefer explicit typed schemas and small modules.
- Keep business rules out of frontend-only validation.
- Use timezone-aware datetimes and transactional service functions for future workflow mutations.
- Keep SQLite and PostgreSQL behavior differences documented.
- Use a hardcoded demonstration actor only; do not add authentication in this take-home.
