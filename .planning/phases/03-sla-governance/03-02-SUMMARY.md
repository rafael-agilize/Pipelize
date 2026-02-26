---
phase: 03-sla-governance
plan: 02
subsystem: database
tags: [django, sla, orm, tdd, postgresql, business-hours]

requires:
  - phase: 03-01
    provides: BusinessHoursCalculator, WorkCalendar model for deadline computation

provides:
  - SLAPolicy model (phase_limit_hours, pipe_limit_hours — both optional)
  - Card SLA fields (sla_status, sla_phase_deadline, sla_pipe_deadline, sla_phase_entered_at)
  - SLAHandler service (initialize_deadlines, reset_phase_deadline, freeze_sla, run_sla_sweep)
  - Migration 0008 adding SLAPolicy table and Card SLA columns

affects:
  - 03-03 (Celery wiring for run_sla_sweep periodic task and REST API)
  - 02-02 (Card lifecycle hooks: call initialize_deadlines on create, reset_phase_deadline on transition)

tech-stack:
  added: []
  patterns:
    - TDD: RED (failing test commit) -> GREEN (implementation commit)
    - SLAHandler uses classmethods — no instance state, safe for Celery tasks
    - run_sla_sweep uses bulk UPDATE WHERE (no row-level locks, expired > late priority)
    - _get_policy/_get_calculator return None on missing related objects (graceful degradation)
    - SLA_STATUS_CHOICES defined at module level before Card model (Python ordering constraint)

key-files:
  created:
    - backend/src/baserow/contrib/pipe/models.py (SLAPolicy model + Card SLA fields + SLA_STATUS_CHOICES)
    - backend/src/baserow/contrib/pipe/migrations/0008_slapolicy_card_sla_fields.py
    - backend/src/baserow/contrib/pipe/services/sla.py (SLAHandler)
    - backend/tests/baserow/contrib/pipe/test_sla_models.py (6 model tests)
    - backend/tests/baserow/contrib/pipe/test_sla_handler.py (13 handler tests)
  modified: []

key-decisions:
  - "SLA_STATUS_CHOICES moved to module top — must precede Card model declaration to avoid NameError"
  - "SLA fields added directly to Card model (Phase 2 already executed) — no CardSLAMixin needed"
  - "initialize_deadlines explicitly sets sla_pipe_deadline/sla_phase_deadline to None when limit is unset — avoids stale values from MagicMock in unit tests"
  - "freeze_sla does NOT change sla_status — frozen at current value per CONTEXT.md audit requirement"
  - "run_sla_sweep: expired checked before late (CONTEXT priority rule); both queries skip is_done_phase=True"
  - "Migration numbered 0008 (not 0005 from plan) — Phase 2 plans already created 0006 and 0007"

patterns-established:
  - "SLAHandler: all methods are classmethods with _get_policy/_get_calculator helpers returning None on missing related objects"
  - "Bulk sweep pattern: UPDATE WHERE with is_done_phase=False filter prevents terminal-phase pollution"
  - "TDD commit sequence: test(RED) -> feat(GREEN) per task"

requirements-completed: [SLA-01, SLA-02, SLA-03, SLA-04]

duration: ~6min
completed: 2026-02-26
---

# Phase 3 Plan 02: SLA Policy Model and Handler Summary

**SLAPolicy model, Card SLA tracking fields, and SLAHandler service with initialize/reset/freeze/sweep lifecycle; 19 tests passing**

## Performance

- **Duration:** ~6 min
- **Started:** 2026-02-26T02:44:32Z
- **Completed:** 2026-02-26T02:50:32Z
- **Tasks:** 2
- **Files modified:** 5 created

## Accomplishments

- SLAPolicy model with optional phase_limit_hours and pipe_limit_hours per pipe (OneToOne)
- Four SLA tracking fields added directly to existing Card model with migration 0008
- SLAHandler service with full deadline lifecycle: initialize on creation, reset on phase transition, freeze at terminal phase, bulk sweep for status updates
- 19 tests passing: 6 model (SLAPolicy CRUD + Card defaults) + 13 handler (5 init + 3 reset + 1 freeze + 4 sweep)

## Task Commits

Each task was committed atomically:

1. **Task 1: SLAPolicy model, Card SLA fields, migration, model tests** - `128cc6a8f` (feat)
2. **Task 2 RED: Failing SLAHandler tests** - `f10caeb52` (test)
3. **Task 2 GREEN: SLAHandler implementation** - `20f61a75b` (feat)

_Note: TDD task split into RED (test) + GREEN (feat) commits per TDD protocol_

## Files Created/Modified

- `backend/src/baserow/contrib/pipe/models.py` — SLA_STATUS_CHOICES, SLAPolicy model, 4 SLA fields on Card
- `backend/src/baserow/contrib/pipe/migrations/0008_slapolicy_card_sla_fields.py` — Creates SLAPolicy table, adds Card SLA columns
- `backend/src/baserow/contrib/pipe/services/sla.py` — SLAHandler with initialize_deadlines, reset_phase_deadline, freeze_sla, run_sla_sweep
- `backend/tests/baserow/contrib/pipe/test_sla_models.py` — 6 model tests (5 SLAPolicy + 1 Card defaults)
- `backend/tests/baserow/contrib/pipe/test_sla_handler.py` — 13 handler tests using mocks + DB fixtures

## Decisions Made

- SLA_STATUS_CHOICES moved above Card model in models.py — Python requires the list to be defined before it's referenced in `choices=`
- SLA fields added directly to Card model (not CardSLAMixin) since Phase 2 had already been executed
- `initialize_deadlines` explicitly sets deadlines to `None` when no corresponding limit — ensures clean state rather than leaving stale values
- `freeze_sla` preserves `sla_status` unchanged — the final status is an audit record per CONTEXT.md
- Migration numbered 0008, not 0005 as planned — Phases 02-03, 02-04 already created migrations 0005, 0006, 0007

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] initialize_deadlines now explicitly nullifies unused deadlines**
- **Found during:** Task 2 (GREEN — test for phase-only init failed)
- **Issue:** Handler didn't set `sla_pipe_deadline = None` when pipe limit was absent; MagicMock card returned MagicMock object instead of None causing assertion failure
- **Fix:** Added explicit `else: card.sla_pipe_deadline = None` branch (and same for phase) in initialize_deadlines
- **Files modified:** backend/src/baserow/contrib/pipe/services/sla.py
- **Verification:** test_initialize_deadlines_phase_only and test_initialize_deadlines_pipe_only both pass
- **Committed in:** 20f61a75b (Task 2 GREEN commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 - Bug)
**Impact on plan:** Fix was necessary for correctness. No scope creep — explicit None assignment is the correct behavior per spec ("sla_pipe_deadline=None" in test requirements).

## Issues Encountered

- Migration number in plan (0005) was stale — actual next number was 0008 due to Phase 2 migrations created during plan 02-02 through 02-04. Written manually as 0008.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- SLAHandler is ready for Celery wiring in 03-03 (periodic `run_sla_sweep` task)
- `initialize_deadlines` and `reset_phase_deadline` ready to be called from Card lifecycle hooks in Phase 2 CardService
- All 4 SLA requirements (SLA-01 through SLA-04) fulfilled

---
*Phase: 03-sla-governance*
*Completed: 2026-02-26*
