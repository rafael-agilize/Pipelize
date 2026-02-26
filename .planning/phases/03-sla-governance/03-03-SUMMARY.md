---
phase: 03-sla-governance
plan: 03
subsystem: sla
tags: [celery, periodic-task, rest-api, sla, card-detail]
dependency_graph:
  requires:
    - 03-01 (WorkCalendar model, BusinessHoursCalculator)
    - 03-02 (SLAPolicy model, Card SLA fields, SLAHandler service)
  provides:
    - sla_check_task Celery Singleton periodic task (1-minute cadence)
    - pipe_sla Celery queue route
    - GET/PUT /api/pipe/pipes/{id}/work-calendar/ REST endpoint
    - GET/PUT /api/pipe/pipes/{id}/sla-policy/ REST endpoint
    - Card detail SLA fields: sla_status, sla_phase_deadline, sla_pipe_deadline, sla_time_remaining_seconds, sla_indicator_color
  affects:
    - Card API (CardSerializer extended with SLA fields)
    - Celery worker configuration (new pipe_sla queue)
tech_stack:
  added:
    - celery_singleton.Singleton (already in env, now used for pipe)
  patterns:
    - Celery Singleton task to prevent duplicate SLA sweeps
    - Module-level task import for testable view-layer task delegation
    - Computed SerializerMethodField for SLA time remaining and indicator color
key_files:
  created:
    - backend/src/baserow/contrib/pipe/tasks.py
    - backend/src/baserow/contrib/pipe/api/sla/__init__.py
    - backend/src/baserow/contrib/pipe/api/sla/serializers.py
    - backend/src/baserow/contrib/pipe/api/sla/views.py
    - backend/src/baserow/contrib/pipe/api/sla/urls.py
    - backend/tests/baserow/contrib/pipe/test_sla_check_task.py
    - backend/tests/baserow/contrib/pipe/test_sla_api.py
  modified:
    - backend/src/baserow/config/settings/base.py (CELERY_TASK_ROUTES)
    - backend/src/baserow/contrib/pipe/api/urls.py (include SLA URLs)
    - backend/src/baserow/contrib/pipe/api/cards/serializers.py (SLA fields on CardSerializer)
decisions:
  - "[03-03]: sla_check_task imported at module level in views.py to enable clean mock patching in tests — avoids local import anti-pattern"
  - "[03-03]: CardSerializer carries SLA fields in both detail and list views — both use same serializer; separating list/detail serializers deferred to future plan if perf needed"
  - "[03-03]: sla_check_task.run() used in integration tests (not .delay()) — CELERY_TASK_ALWAYS_EAGER=True in test settings makes both equivalent; .run() is cleaner"
  - "[03-03]: PromiseProxy resolved via _get_current_object() in Singleton assertion test — Celery tasks are lazy proxies until app finalizes"
metrics:
  duration_minutes: 9
  completed_date: "2026-02-26"
  tasks_completed: 2
  tests_written: 24
  files_created: 7
  files_modified: 3
---

# Phase 03 Plan 03: SLA Celery Task and REST API Summary

**One-liner:** sla_check_task Celery Singleton on pipe_sla queue with REST API for WorkCalendar and SLAPolicy CRUD and card detail SLA indicator fields.

## What Was Built

### Task 1: sla_check_task Celery Singleton

Created `backend/src/baserow/contrib/pipe/tasks.py` following the existing `baserow.core.usage.tasks` Singleton pattern:

- `sla_check_task` registered as `celery_singleton.Singleton` on `pipe_sla` queue
- `raise_on_duplicate=False` — duplicate invocations silently dropped
- `soft_time_limit` and `time_limit` both set to 60 seconds (1 minute cadence)
- `setup_periodic_tasks` registers 1-minute schedule via `@app.on_after_finalize.connect`
- `CELERY_TASK_ROUTES` updated in `settings/base.py` to route task to `pipe_sla` queue

### Task 2: SLA REST API + Card Detail SLA Fields

Created SLA API package at `api/sla/`:

- `WorkCalendarView` — GET/PUT `/api/pipe/pipes/{id}/work-calendar/`
- `SLAPolicyView` — GET/PUT `/api/pipe/pipes/{id}/sla-policy/`
- SLAPolicy PUT triggers immediate `sla_check_task.delay()` (Pitfall 4)
- `CardSerializer` extended with SLA fields: `sla_status`, `sla_phase_deadline`, `sla_pipe_deadline`, `sla_time_remaining_seconds` (computed), `sla_indicator_color` (computed)
- Indicator colors: `green` (on_time), `yellow` (late), `red` (expired)

### Tests

**test_sla_check_task.py** — 8 tests:
- Metadata: Singleton check, queue=pipe_sla, raise_on_duplicate=False, calls run_sla_sweep
- Integration: sweep marks late, sweep marks expired, expired overrides late, skips done-phase cards

**test_sla_api.py** — 16 tests:
- WorkCalendar GET/PUT/404/create
- SLAPolicy GET/PUT/404/task trigger/create
- Card detail: all SLA fields present, green/yellow/red colors, time_remaining None/positive, list endpoint has SLA fields

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test URL paths corrected to match actual pipe API structure**
- Found during: Task 2 test writing
- Issue: Test paths used `/api/pipes/{id}/...` but pipe API is mounted at `/api/pipe/` prefix via `PipeApplicationType.get_api_urls()`, making actual paths `/api/pipe/pipes/{id}/...`
- Fix: Updated all test URL paths to use `/api/pipe/pipes/{id}/...` prefix
- Files modified: `tests/baserow/contrib/pipe/test_sla_api.py`
- Commit: 3f79260a7

**2. [Rule 1 - Bug] Celery PromiseProxy Singleton assertion**
- Found during: Task 1 test verification
- Issue: `type(sla_check_task)` returns `PromiseProxy` not `Singleton` — Celery tasks are lazy proxies until resolved
- Fix: Used `sla_check_task._get_current_object()` to resolve the real task type before asserting Singleton subclass
- Files modified: `tests/baserow/contrib/pipe/test_sla_check_task.py`
- Commit: 227065e16

**3. [Rule 2 - Missing functionality] Module-level task import for testable views**
- Found during: Task 2 — patch target `baserow.contrib.pipe.api.sla.views.sla_check_task` fails when task is imported inside function body
- Fix: Moved `sla_check_task` import to module level in `views.py` to enable clean mock patching
- Files modified: `backend/src/baserow/contrib/pipe/api/sla/views.py`
- Commit: 3f79260a7

**4. [Rule 1 - Bug] Integration tests used `data_fixture` pattern from existing pipe tests**
- Found during: Task 1 integration tests
- Issue: `User.objects.create_user()` requires `username` argument in Baserow's auth model; plain Django User creation failed
- Fix: Replaced manual user/workspace creation with `data_fixture.create_user()` and `data_fixture.create_workspace(user=user)` matching the codebase pattern
- Files modified: `tests/baserow/contrib/pipe/test_sla_check_task.py`
- Commit: 227065e16

## Success Criteria Verification

- [x] sla_check_task is a Celery Singleton on pipe_sla queue with 1-minute schedule
- [x] CELERY_TASK_ROUTES includes pipe_sla queue mapping
- [x] GET/PUT /api/pipe/pipes/{id}/work-calendar/ and /sla-policy/ work correctly
- [x] Card detail API includes sla_status + sla_time_remaining_seconds + sla_indicator_color
- [x] SLA indicators: green=on_time, yellow=late, red=expired (CONTEXT colors)
- [x] SLAPolicy save triggers immediate sla_check_task.delay() (Pitfall 4)
- [x] All 24 tests pass (8 task + 16 API)

## Self-Check: PASSED
