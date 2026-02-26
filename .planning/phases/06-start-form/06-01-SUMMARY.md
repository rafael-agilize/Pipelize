---
phase: 06-start-form
plan: 01
subsystem: backend/pipe/start_form
tags: [model, migration, handler, api, rest, start-form]
dependency_graph:
  requires:
    - 05-01 (CardHandler.create_card — reused for card creation from form submission)
    - 02-01 (PhaseHandler.create_default_phases — hook point for StartForm auto-creation)
  provides:
    - StartForm model with OneToOne pipe relation, field_options JSON ordering, public/token
    - StartFormHandler with get, update, submit methods
    - REST API: GET/PATCH /api/pipe/{pipe_id}/start-form/ and POST /api/pipe/{pipe_id}/start-form/submit/
  affects:
    - 06-02 (guest/public form access — depends on get_public_form_by_token and StartFormDisabledError)
tech_stack:
  added: []
  patterns:
    - StartForm auto-created in create_default_phases() transaction block
    - field_options JSONField array order = form field display order (drag-to-reorder without extra column)
    - token SlugField pattern from database View.slug
    - user=None guard in CardHandler.create_card() for future guest submission support
key_files:
  created:
    - backend/src/baserow/contrib/pipe/migrations/0013_start_form.py
    - backend/src/baserow/contrib/pipe/api/start_form/__init__.py
    - backend/src/baserow/contrib/pipe/api/start_form/errors.py
    - backend/src/baserow/contrib/pipe/api/start_form/serializers.py
    - backend/src/baserow/contrib/pipe/api/start_form/views.py
  modified:
    - backend/src/baserow/contrib/pipe/models.py
    - backend/src/baserow/contrib/pipe/handler.py
    - backend/src/baserow/contrib/pipe/exceptions.py
    - backend/src/baserow/contrib/pipe/operations.py
    - backend/src/baserow/contrib/pipe/apps.py
    - backend/src/baserow/contrib/pipe/api/urls.py
decisions:
  - StartForm auto-created in create_default_phases() transaction — always exactly one StartForm per pipe from day one
  - field_options JSONField array order IS the form field order — no separate order column needed, drag-to-reorder is a PATCH with reordered array
  - user=None guarded in CardHandler.create_card() now (not deferred to 06-02) — cleaner than a last-minute patch
  - migration numbered 0013 (plan said 0007 — pre-existing migrations already used 0007-0012)
metrics:
  duration: 7 min
  completed: 2026-02-26
  tasks_completed: 2
  files_modified: 11
---

# Phase 06 Plan 01: StartForm Model, Handler, and API Summary

One-liner: StartForm backend — OneToOne pipe model, PATCH config API, POST authenticated card submission, auto-created on pipe init.

## What Was Built

### StartForm Model (`models.py`)

Added `StartForm` with:
- `pipe` — OneToOneField to Pipe (one form per pipe, auto-created disabled)
- `title`, `description` — configurable form header text
- `field_options` — JSONField storing an ordered list of `{field_id, help_text}` dicts; array order = form display order
- `public` — BooleanField(default=False), indexed; False = disabled, True = accepting submissions
- `token` — SlugField with `default=secrets.token_urlsafe`, unique, indexed — for public/guest access (06-02)

### Handler (`handler.py`)

Added `StartFormHandler` with:
- `get_start_form(pipe_id)` — fetches with select_related for permission checks
- `get_public_form_by_token(token)` — validates public flag before returning (for 06-02)
- `update_start_form(user, form, **kwargs)` — updates title/description/field_options/public
- `get_first_phase(pipe)` — resolves first phase by order for card placement
- `submit(user, form, data)` — filters data to enabled fields, creates card in first phase

Fixed `CardHandler.create_card()`: guarded `user.pk` and `user.first_name` access with `user.pk if user else None` / `user.first_name if user else "Guest"`.

Auto-creation hook added at end of `create_default_phases()` transaction: `StartForm.objects.create(pipe=pipe)`.

### Exceptions (`exceptions.py`)

- `StartFormNotFoundError` — when no StartForm exists for a pipe_id
- `StartFormDisabledError` — when public=False and guest submits (for 06-02)
- `NoPhaseAvailableError` — when pipe has no phases (cannot create card)

### Operation Types (`operations.py`)

- `ReadStartFormOperationType` — `pipe.start_form.read`
- `UpdateStartFormOperationType` — `pipe.start_form.update`
- `SubmitStartFormOperationType` — `pipe.start_form.submit`

All registered in `PipeConfig.ready()`.

### REST API (`api/start_form/`)

**`StartFormConfigView`** at `GET/PATCH /api/pipe/{pipe_id}/start-form/`
- GET returns full form config for admin
- PATCH updates any subset of title, description, field_options, public
- Permission: ReadStartFormOperationType / UpdateStartFormOperationType

**`SubmitStartFormView`** at `POST /api/pipe/{pipe_id}/start-form/submit/`
- Creates a card in the first phase with filtered field data
- Returns `{"card_id": N, "card_number": N}` with HTTP 201
- Permission: SubmitStartFormOperationType

### Migration (`0013_start_form.py`)

Creates `pipe_startform` table with all fields, unique constraints on `pipe_id` and `token`, db_index on `public`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Migration numbered 0013 instead of 0007**
- **Found during:** Task 1
- **Issue:** Plan specified migration 0007, but migrations 0007-0012 already existed from previous phases
- **Fix:** Named migration 0013_start_form.py to follow actual sequence
- **Files modified:** `migrations/0013_start_form.py`

None other — plan executed as written.

## Self-Check

### Files exist

- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/migrations/0013_start_form.py` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/api/start_form/views.py` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/api/start_form/serializers.py` — FOUND
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/api/start_form/errors.py` — FOUND

### Commits exist

- `4c10a0c18` — feat(06-01): StartForm model, migration, handler and auto-creation hook
- `57da2f501` — feat(06-01): StartForm REST API — admin config and authenticated submission

## Self-Check: PASSED
