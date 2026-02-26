---
phase: 08-wire-sla-lifecycle
plan: 01
subsystem: api
tags: [sla, celery, django, lifecycle]

# Dependency graph
requires:
  - phase: 03-sla-governance
    provides: SLAHandler, SLAPolicy, BusinessHoursCalculator, sla_check_task, SLA model fields on Card
  - phase: 05-automations
    provides: dispatch_pipe_sla_automations, reset_pipe_automation_config_on_transition

provides:
  - SLA deadlines initialized on every new card via CardHandler.create_card()
  - SLA deadlines frozen/reset/reinitialized on every card transition via CardService.transition_card()
  - "approaching" (75% threshold) state detection in run_sla_sweep()
  - SLA sweep interval set to 5 minutes

affects:
  - 08-02-PLAN (frontend SLA badge should display "approaching" status)

# Tech tracking
tech-stack:
  added: []
  patterns: [local-import-to-avoid-circular-imports, sla-lifecycle-hooks-in-transaction]

key-files:
  created:
    - backend/src/baserow/contrib/pipe/migrations/0016_card_approaching_status.py
  modified:
    - backend/src/baserow/contrib/pipe/handler.py
    - backend/src/baserow/contrib/pipe/service.py
    - backend/src/baserow/contrib/pipe/services/sla.py
    - backend/src/baserow/contrib/pipe/models.py
    - backend/src/baserow/contrib/pipe/tasks.py

key-decisions:
  - "SLA hooks use local imports inside methods to avoid circular import chains (same pattern as existing automation imports)"
  - "SLA hook in transition_card executes BEFORE reset_pipe_automation_config_on_transition to prevent stale status during automation reset"
  - "approaching query filters sla_status=on_time to avoid re-processing cards already marked late/expired"
  - "SLA_CHECK_MINUTES changed from 1 to 5 — 5-minute interval sufficient for approaching/late/expired detection accuracy"

patterns-established:
  - "SLA lifecycle pattern: initialize on create, reset/freeze/reinitialize on transition, bulk update in sweep"
  - "Approaching detection: per-policy loop with 75% threshold, filters only on_time cards"

requirements-completed: [SLA-01, SLA-02, SLA-03, SLA-04, SLA-06, AUTO-03, AUTO-04]

# Metrics
duration: 8min
completed: 2026-02-26
---

# Phase 08 Plan 01: Wire SLA Lifecycle Summary

**SLA deadlines now initialize on card creation, reset/freeze on transitions, and sweep detects approaching (75%), late, and expired states via 5-minute Celery task**

## Performance

- **Duration:** 8 min
- **Started:** 2026-02-26T18:42:12Z
- **Completed:** 2026-02-26T18:50:00Z
- **Tasks:** 2
- **Files modified:** 5 (+ 1 created)

## Accomplishments

- Connected `SLAHandler.initialize_deadlines(card)` into `CardHandler.create_card()` inside `transaction.atomic()`, after `Card.objects.create()` and before `CardPhaseHistory`
- Connected `SLAHandler.freeze_sla/initialize_deadlines/reset_phase_deadline` into `CardService.transition_card()` before automation config reset — 3 cases: done phase (freeze), reopen from done (reinitialize), normal move (reset)
- Added "approaching" (75% phase-time threshold) as a new SLA status with migration, sweep detection, and correct transitions to late/expired
- Updated SLA sweep from 1-minute to 5-minute interval

## Task Commits

Each task was committed atomically:

1. **Task 1: Wire SLA lifecycle into create_card and transition_card** - `7f135757d` (feat)
2. **Task 2: Add approaching status and update sweep interval** - `d06eedf5f` (feat)

## Files Created/Modified

- `backend/src/baserow/contrib/pipe/handler.py` - Added SLAHandler.initialize_deadlines(card) call inside create_card transaction
- `backend/src/baserow/contrib/pipe/service.py` - Added SLA freeze/reinitialize/reset logic in transition_card before automation config reset
- `backend/src/baserow/contrib/pipe/services/sla.py` - Added timedelta import, approaching detection in run_sla_sweep, updated expired/late queries to include approaching, updated reset_phase_deadline to also reset approaching status
- `backend/src/baserow/contrib/pipe/models.py` - Added ("approaching", "Approaching") to SLA_STATUS_CHOICES, updated max_length from 10 to 11
- `backend/src/baserow/contrib/pipe/tasks.py` - Changed SLA_CHECK_MINUTES from 1 to 5, updated docstrings
- `backend/src/baserow/contrib/pipe/migrations/0016_card_approaching_status.py` - Migration to alter sla_status field with new choices and max_length=11

## Decisions Made

- Used local imports for SLAHandler inside method bodies (same pattern as existing `reset_pipe_automation_config_on_transition`) to avoid circular import chains
- SLA hook placed BEFORE `reset_pipe_automation_config_on_transition` to ensure SLA status is updated before automation config is cleared (prevents stale status during concurrent sweep)
- Approaching detection only re-processes `sla_status="on_time"` cards to avoid duplicate transitions on already-approaching cards

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required. Run `docker exec baserow-backend-1 python manage.py migrate pipe` to apply migration 0016.

## Next Phase Readiness

- SLA lifecycle is now fully wired end-to-end: cards get deadlines on creation, deadlines reset/freeze on transitions, sweep detects all states
- AUTO-03 and AUTO-04 automation triggers now have complete upstream wiring via the sweep
- Ready for Phase 08-02: frontend SLA badge and deadline display components

---
*Phase: 08-wire-sla-lifecycle*
*Completed: 2026-02-26*
