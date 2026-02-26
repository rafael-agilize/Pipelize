---
phase: 06-start-form
plan: 02
subsystem: backend/pipe/start_form/public + frontend/pipe/start_form
tags: [api, throttling, AllowAny, vue, nuxt, public-form, guest-access]
dependency_graph:
  requires:
    - 06-01 (StartForm model, get_public_form_by_token, StartFormDisabledError, StartFormHandler.submit)
  provides:
    - PublicStartFormMetaView (GET, AllowAny) at /api/pipe/start-form/{token}/
    - PublicSubmitStartFormView (POST, AllowAny + StartFormAnonThrottle) at /api/pipe/start-form/{token}/submit/
    - StartFormAnonThrottle — IP-based rate limiting, 20/hour, env-configurable
    - Standalone Vue page at /start-form/:token — renders form, handles submission, shows confirmation
    - startForm.js API service
    - StartFormGuestField, StartFormSubmitted, StartFormPoweredBy components
  affects:
    - 07 (Kanban) — no dependency
tech_stack:
  added: []
  patterns:
    - AllowAny + authentication_classes=[] for fully public endpoints
    - SimpleRateThrottle with scope + get_cache_key for IP-based limiting
    - REST_FRAMEWORK.setdefault('DEFAULT_THROTTLE_RATES', {}) pattern for additive throttle config
    - useAsyncData() with error handling via try/catch in async callback
    - extendPages() in module.js for standalone route registration
    - definePageMeta({ layout: false }) for pages with no app chrome
key_files:
  created:
    - backend/src/baserow/contrib/pipe/throttling.py
    - web-frontend/modules/pipe/services/startForm.js
    - web-frontend/modules/pipe/pages/startForm.vue
    - web-frontend/modules/pipe/components/StartFormGuestField.vue
    - web-frontend/modules/pipe/components/StartFormSubmitted.vue
    - web-frontend/modules/pipe/components/StartFormPoweredBy.vue
  modified:
    - backend/src/baserow/contrib/pipe/api/start_form/views.py
    - backend/src/baserow/contrib/pipe/api/urls.py
    - backend/src/baserow/config/settings/base.py
    - web-frontend/modules/pipe/module.js
decisions:
  - AllowAny + authentication_classes=[] on public views — disables JWT auth entirely for token-based endpoints, consistent with database module form patterns
  - REST_FRAMEWORK.setdefault('DEFAULT_THROTTLE_RATES') — additive pattern ensures start_form_anon is always registered regardless of BASEROW_MAX_CONCURRENT_USER_REQUESTS
  - /start-form/:token route path — avoids collision with database module /form/:slug
  - definePageMeta({ layout: false }) — no Baserow app chrome for standalone public form page
metrics:
  duration: 4 min
  completed: 2026-02-26
  tasks_completed: 2
  files_modified: 10
---

# Phase 06 Plan 02: Public Guest Form Access Summary

One-liner: Public Start Form — AllowAny API endpoints with IP throttling and standalone Nuxt page at /start-form/:token.

## What Was Built

### Backend: Public API Endpoints

**`StartFormAnonThrottle`** (`throttling.py`)
- Extends `SimpleRateThrottle` from DRF
- `scope = "start_form_anon"` — keyed by IP via `get_ident(request)` (uses REMOTE_ADDR or X-Forwarded-For)
- Rate configurable via `PIPE_START_FORM_RATE_LIMIT` env var (default: `20/hour`)

**Settings** (`base.py`)
- `REST_FRAMEWORK.setdefault("DEFAULT_THROTTLE_RATES", {})` — additive, works whether or not concurrent-user throttling is enabled
- `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["start_form_anon"] = os.getenv("PIPE_START_FORM_RATE_LIMIT", "20/hour")`

**`PublicStartFormMetaView`** (GET `/api/pipe/start-form/{token}/`)
- `permission_classes = (AllowAny,)` + `authentication_classes = []`
- Calls `StartFormHandler.get_public_form_by_token(token)` — returns 404 for missing, 409 for disabled
- Returns full `StartFormSerializer` data

**`PublicSubmitStartFormView`** (POST `/api/pipe/start-form/{token}/submit/`)
- `AllowAny` + `throttle_classes = [StartFormAnonThrottle]`
- Guest submission: `StartFormHandler.submit(user=None, form, data)` — creates card with `user=None`
- Returns `{"card_id": N, "card_number": N}` with 201 Created
- Returns 429 when rate limit exceeded

### Frontend: Standalone Public Form Page

**`services/startForm.js`**
- `getMetaInformation(token)` — GET `/pipe/start-form/{token}/`
- `submit(token, values)` — POST `/pipe/start-form/${token}/submit/` with `{ data: values }`

**`module.js`** (updated)
- `extendPages()` registers `/start-form/:token` → `pages/startForm.vue`
- Route named `pipe-start-form` — no collision with database module's `/form/:slug`

**`pages/startForm.vue`**
- `definePageMeta({ layout: false })` — no Baserow app chrome
- `useAsyncData()` fetches form metadata on mount; handles 404 (form not found) and 409 (form disabled)
- Renders title, description, then each `field_options` item via `StartFormGuestField`
- Required field validation before submit; per-field inline error display
- On success: replaces form with `StartFormSubmitted` confirmation
- On rate-limit (429): shows "Too many submissions" error
- Centered layout, max-width 600px, white card on grey background

**`components/StartFormGuestField.vue`**
- Maps pipe field types to HTML inputs: `text`, `long_text` → textarea, `number/currency` → number, `boolean` → checkbox, `single_select` → select, `date` → date, `cpf`/`cnpj` → text with placeholder
- `assignee_select` and `connector` field types show "not available on public forms" message
- Red border + error message below field when `error` prop is truthy

**`components/StartFormSubmitted.vue`**
- Checkmark SVG icon, "Your submission was received" heading
- "Submit another response" button — emits `reset` event to parent, which resets form state

**`components/StartFormPoweredBy.vue`**
- "Powered by Baserow" footer with link to baserow.io
- Centered, muted text — consistent with database module's `FormViewPoweredBy.vue`

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check

### Files exist

- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/throttling.py` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/api/start_form/views.py` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/api/urls.py` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/config/settings/base.py` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/services/startForm.js` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/pages/startForm.vue` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/components/StartFormGuestField.vue` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/components/StartFormSubmitted.vue` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/components/StartFormPoweredBy.vue` — FOUND

### Commits exist

- `e99f5161b` — feat(06-02): public AllowAny API endpoints with IP-based rate limiting
- `951c0a302` — feat(06-02): standalone public form page with service and UI components

## Self-Check: PASSED
