---
status: complete
phase: 06-start-form
source: 06-01-SUMMARY.md, 06-02-SUMMARY.md
started: 2026-02-26T18:00:00Z
updated: 2026-02-26T18:46:00Z
---

## Current Test

[testing complete]

## Tests

### 1. StartForm Auto-Creation on Pipe Init
expected: Creating a new pipe auto-creates a StartForm. GET /api/pipe/pipe/{pipe_id}/start-form/ returns form config with title, description, field_options, public=false, and a token.
result: pass

### 2. Admin PATCH Start Form Config
expected: PATCH /api/pipe/pipe/{pipe_id}/start-form/ updates title, description, field_options, and public flag. GET returns updated values.
result: pass

### 3. Authenticated Card Submission via Start Form
expected: POST /api/pipe/pipe/{pipe_id}/start-form/submit/ with field data creates a card in the first phase. Returns {"card_id": N, "card_number": N} with HTTP 201.
result: pass

### 4. Public Form Metadata Endpoint (AllowAny)
expected: GET /api/pipe/pipe/start-form/{token}/ returns form metadata without authentication when form is public. Returns 404 for invalid token and 409 when form is disabled (public=false).
result: pass

### 5. Public Guest Submission with Rate Limiting
expected: POST /api/pipe/pipe/start-form/{token}/submit/ creates a card without authentication when form is public. Returns 201 with card info.
result: pass

### 6. Public Form Page Renders at /start-form/:token
expected: Navigating to /start-form/{token} in browser shows a standalone form page (no Baserow app chrome) with title, description, fields, and "Powered by Baserow" footer.
result: issue
reported: "Route not registered — __dirname is not defined in ESM context within extendPages callback in module.js. Frontend showed Nuxt 'Page not found' error."
severity: blocker
fix_applied: "Changed module.js to resolve page path via createResolver before the extendPages callback, avoiding __dirname in ESM. Also fixed startForm.js service URL prefix from /pipe/start-form/ to /pipe/pipe/start-form/ (double pipe prefix from app type registration)."

### 7. Public Form Validation and Submission UI
expected: Filling fields and submitting shows "Your submission was received" confirmation with option to submit another response.
result: pass

### 8. Public Form Error States
expected: Invalid token shows "Form not found" error. Disabled form (public=false) shows "Form unavailable" message.
result: pass

## Summary

total: 8
passed: 7
issues: 1
pending: 0
skipped: 0

## Gaps

- truth: "Public form page renders at /start-form/:token"
  status: fixed
  reason: "Two bugs: (1) __dirname not defined in ESM extendPages callback — route never registered. (2) Frontend service URL missing double pipe prefix — API calls returned 404."
  severity: blocker
  test: 6
  root_cause: "module.js used path.resolve(__dirname, ...) inside extendPages callback which runs in ESM context where __dirname is undefined. startForm.js service used /pipe/start-form/ but correct URL is /pipe/pipe/start-form/ due to app type URL prefix."
  artifacts:
    - path: "web-frontend/modules/pipe/module.js"
      issue: "__dirname not available in ESM extendPages callback"
    - path: "web-frontend/modules/pipe/services/startForm.js"
      issue: "Missing double pipe prefix in API URLs"
  missing:
    - "Use createResolver resolve() instead of path.resolve(__dirname) for page path"
    - "Use /pipe/pipe/start-form/ prefix matching backend URL registration"
  debug_session: ""
