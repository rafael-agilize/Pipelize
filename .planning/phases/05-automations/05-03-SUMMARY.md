---
phase: 05-automations
plan: 03
subsystem: automation
tags: [celery, django-signals, sla, recursion-guard, pipe-automation]

# Dependency graph
requires:
  - phase: 05-01
    provides: PipeCardEntersPhaseTriggerServiceType, PipeCardLeavesPhaseTriggerServiceType, CardService.transition_card
  - phase: 05-02
    provides: dispatch_pipe_sla_automations, reset_pipe_automation_config_on_transition, SLALateTriggerServiceType, SLAExpiredTriggerServiceType
provides:
  - Functional recursion depth cap (depth reads from _dispatch_depth signal kwarg, not hardcoded 0)
  - SLA sweep now dispatches automations for newly-late and newly-expired cards before bulk update
  - CardService.transition_card resets PipeAutomationConfig.late_fired on phase change
affects: [phase-06, any feature using CardService.transition_card, SLAHandler.run_sla_sweep]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Signal kwargs for recursion depth: _dispatch_depth passed through card_phase_changed.send() and read in _signal_receiver"
    - "Identify-then-dispatch pattern: collect newly-breached cards before bulk update so automations fire once per breach"
    - "Defensive dispatch: broad except around automation dispatch so SLA status update never blocked by automation failure"

key-files:
  created: []
  modified:
    - backend/src/baserow/contrib/pipe/automation/service_types.py
    - backend/src/baserow/contrib/pipe/service.py
    - backend/src/baserow/contrib/pipe/services/sla.py

key-decisions:
  - "_dispatch_depth is passed as a kwarg through card_phase_changed.send() — Django signals transparently forward extra kwargs to all receivers"
  - "run_sla_sweep dispatches automations BEFORE bulk update so dispatch_pipe_sla_automations sees card in pre-breach state (sla_status still on_time/late)"
  - "reset_pipe_automation_config_on_transition placed inside transaction.atomic() in transition_card — reset rolls back with the transition if transaction fails"
  - "Automation dispatch wrapped in broad except Exception — SLA governance (status update) takes priority over automation delivery"

patterns-established:
  - "Recursion depth flows through Django signal kwargs, not hardcoded — always read from kwargs.get('_dispatch_depth', 0)"
  - "SLA sweep: identify -> dispatch -> bulk update (never dispatch after bulk update)"

requirements-completed: [AUTO-01, AUTO-02, AUTO-03, AUTO-04, AUTO-05]

# Metrics
duration: 3min
completed: 2026-02-26
---

# Phase 5 Plan 03: Automation Gap Closure Summary

**Four automation wiring gaps closed: recursion depth cap functional, SLA sweep dispatches triggers, phase transition resets late_fired flag**

## Performance

- **Duration:** 3 min
- **Started:** 2026-02-26T15:03:19Z
- **Completed:** 2026-02-26T15:05:33Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Fixed recursion depth cap — `_handle_signal` now reads depth from signal kwargs instead of hardcoding 0, making the cap of 3 functional
- Wired SLA sweep to automation dispatch — `run_sla_sweep` now identifies newly-late and newly-expired cards before bulk update and calls `dispatch_pipe_sla_automations` for each
- Wired phase transition to reset `PipeAutomationConfig.late_fired` — `CardService.transition_card` calls `reset_pipe_automation_config_on_transition` after `card.save()`, enabling re-fire in new phase

## Task Commits

Each task was committed atomically:

1. **Task 1: Fix recursion depth cap and wire _dispatch_depth through signal** - `23e2907b5` (fix)
2. **Task 2: Wire SLA sweep to automation dispatch and wire transition_card to reset PipeAutomationConfig** - `116c9f49a` (fix)

**Plan metadata:** (docs commit — see below)

## Files Created/Modified
- `backend/src/baserow/contrib/pipe/automation/service_types.py` - Both `_signal_receiver` methods extract `_dispatch_depth` from kwargs; both `_handle_signal` methods accept `dispatch_depth=0` and assign to `current_depth`
- `backend/src/baserow/contrib/pipe/service.py` - `transition_card` accepts `_dispatch_depth=0`, passes it through `card_phase_changed.send()`, and calls `reset_pipe_automation_config_on_transition` after `card.save()`
- `backend/src/baserow/contrib/pipe/services/sla.py` - `run_sla_sweep` rewritten to collect `newly_expired` and `newly_late` card lists before bulk updates and dispatch automations for each

## Decisions Made
- `_dispatch_depth` kwarg flows through the Django signal transparently — no changes needed to the `card_phase_changed` Signal definition, just the `.send()` call and the receiver
- `dispatch_pipe_sla_automations` import placed inside the loop body to avoid circular imports at module level
- Broad `except Exception` around dispatch calls — SLA status update must not be blocked by automation failures (SLA governance > automation delivery)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None — all verification commands passed on first attempt after code changes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- All four automation wiring gaps from 05-VERIFICATION.md are closed
- Phase 5 Automations engine is fully wired end-to-end: triggers fire on phase transitions, SLA sweeps dispatch automations, recursion depth cap prevents infinite loops
- Phase 6 can proceed with confidence that automation infrastructure is correct

---
*Phase: 05-automations*
*Completed: 2026-02-26*
