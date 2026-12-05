# API Contract

Base path: `/api`. OpenAPI: `/api/openapi.json`; Swagger UI: `/api/docs`. Authentication is intentionally absent and all activity uses the server-side demonstration actor.

The React UI uses relative `/api` requests through `frontend/src/lib/api.ts`. In Vite development, `/api` is proxied to Django. In compiled evaluator mode, Django and the frontend share the same origin.

## Common errors

Business validation and invalid transitions return HTTP 422:

```json
{"error":{"code":"transition_not_permitted","message":"The requested stage transition is not permitted."}}
```

A stale stage mutation returns HTTP 409 with code `stale_workflow_state`. Known SQLite `locked`/`busy` contention returns HTTP 503 with code `database_temporarily_busy`. Missing UUID resources return HTTP 404.

## Jobs and stages

`GET /api/jobs` returns active jobs:

```json
[{"id":"<uuid>","slug":"founding-engineer","title":"Founding Engineer","is_active":true}]
```

`GET /api/jobs/{job_id}/stages` returns active job-owned stages with `id`, `code`, `name`, `sort_order`, `is_initial`, `is_terminal`, `terminal_outcome`, and `is_active`.

## Application list

`GET /api/applications?search=aarav&job_id=<uuid>&stage_id=<uuid>&sort=submitted_at_desc&page=1&page_size=20`

The response contains `items`, `page`, `page_size`, `total`, `has_next`, and `has_previous`. List items include submitted contact snapshots, job, current stage, stage version, submitted time, profile, and resume availability booleans. Search combines name, email, and phone with OR, then applies job/stage filters. Phone-like search terms are normalized to digits and matched against each application's submitted-phone snapshot, so formatted and unformatted terms (including partial terms and country codes) work without using the applicant's mutable current phone. If a requested page is beyond the last page, the response clamps `page` to the last valid page; an empty result set returns page 1.

## Application detail

`GET /api/applications/{application_id}` returns:

- Applicant current identity and submitted snapshots;
- job, current stage, stage version, and timestamps;
- city, free-text experience, LinkedIn, cover letter, project links, and role answers;
- resume metadata (`uploaded_pdf` with controlled `download_url`, or `external_link` with `external_url`);
- configured allowed transitions, target identifiers, kind, label, and reason requirement.

The client should render the returned transition list rather than infer permission from stage order.

## Ingestion profiles

### Generic JSON with external resume

`POST /api/applications`:

```json
{
  "full_name":"Fictional Candidate",
  "email":"candidate@example.test",
  "phone":"+91 90000 00000",
  "job_slug":"sales-executive",
  "profile":"generic",
  "resume_url":"https://example.test/resumes/candidate.pdf",
  "cover_letter":"Optional fictional cover letter.",
  "experience_text":"2.5 years",
  "project_links":[],
  "role_answers":{}
}
```

The response is HTTP 201 with `id`, job, initial current stage, `stage_version: 1`, and profile. The server chooses the initial stage and actor.

### Generic multipart upload

`POST /api/applications/upload` uses `multipart/form-data` with required `full_name`, `email`, `phone`, and `resume_file` (PDF). It accepts optional `job_id` or `job_slug`, `profile` (default `generic`), city, experience text, LinkedIn, cover letter, `project_links_json`, and `role_answers_json`. The response shape is the same 201 creation response. Founding Engineer profile intentionally requires the external URL and is rejected if an upload is supplied.

A local upload must have a `.pdf` name, be at most 5 MiB, and begin with `%PDF-`. The check is only basic file validation, not malware scanning. Phone input is preserved as submitted but must contain 7-15 digits after formatting characters are removed; this is not full international phone-number validation. Invalid phone input returns the stable 422 `invalid_phone` error on both database backends.

## Stage mutation

`PATCH /api/applications/{application_id}/stage`:

```json
{
  "target_stage_id":"<configured-target-uuid>",
  "expected_stage_id":"<current-stage-uuid>",
  "expected_stage_version":1,
  "reason":null
}
```

A successful HTTP 200 response returns `application_id`, the new `current_stage`, incremented `stage_version`, and `history_id`. Reasons are required by configured transition or for backward/reject/reopen/withdraw kinds. The update and history insert are atomic. A valid but missing application UUID returns HTTP 404 with `{"error":{"code":"not_found",...}}`; malformed UUIDs remain framework-generated typed 422 validation responses. The response's allowed transitions are filtered through the same transition eligibility validation used by the mutation service, so disabled, inactive, cross-job, terminal, and invalid-kind configuration rows are not advertised.

## History, notes, and activity

- `GET /api/applications/{id}/history` returns chronological history with source/destination IDs, name snapshots, kind, reason, server actor, and timestamp.
- `GET /api/applications/{id}/notes` returns chronological notes.
- `POST /api/applications/{id}/notes` accepts `{ "body": "Trimmed non-empty note" }` and returns HTTP 201 with the server actor and timestamp. Blank or overlong notes are rejected.
- `GET /api/applications/{id}/activity` returns one typed chronological stream. `activity_type` is `stage_change` or `note`; equal timestamps are deterministically ordered by type and UUID.

## Resume access

`GET /api/applications/{id}/resume`:

- for a local PDF, returns an attachment named `resume.pdf`, `Content-Type: application/pdf`, and `X-Content-Type-Options: nosniff`;
- for an external URL, returns JSON link metadata and does not fetch the URL;
- for missing local storage, returns a safe domain error without exposing a filesystem path.

Unknown API paths return a JSON 404 error rather than the React shell. Unknown extensionless non-API browser paths may receive the compiled React shell for client-side routing; static, media, admin, and file-like paths are never handled by the SPA fallback.
