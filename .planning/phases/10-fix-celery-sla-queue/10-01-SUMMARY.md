---
phase: 10-fix-celery-sla-queue
plan: "01"
subsystem: infra
tags: [celery, docker, sla, queue, workers]

# Dependency graph
requires:
  - phase: 08-wire-sla-lifecycle
    provides: sla_check_task and CELERY_TASK_ROUTES routing sla_check_task to pipe_sla queue
  - phase: 05-automations
    provides: automation trigger dispatch on SLA breach events
provides:
  - Celery worker consuming pipe_sla queue in standard and combined worker modes
  - sla_check_task executed every 5 minutes via beat scheduler
affects:
  - Any phase adding new task queues (follow same pattern: add queue to both -Q branches)

# Tech tracking
tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified:
    - backend/docker/docker-entrypoint.sh

key-decisions:
  - "pipe_sla queue added to both standard (-Q celery,automation_workflow,pipe_sla) and combined worker (-Q celery,export,automation_workflow,pipe_sla) branches — both paths must be updated or combined mode silently drops SLA tasks"
  - "pipe_sla queue placed on default worker (not export worker) per CONTEXT.md discretion decision"

patterns-established:
  - "New task queues must be added to both if/else branches inside celery-worker case block in docker-entrypoint.sh"

requirements-completed: [SLA-03, SLA-04, AUTO-03, AUTO-04]

# Metrics
duration: 1min
completed: 2026-02-27
---

# Phase 10 Plan 01: Fix Celery SLA Queue Summary

**pipe_sla queue added to both Celery worker branches in docker-entrypoint.sh so sla_check_task now executes every 5 minutes**

## Performance

- **Duration:** 1 min
- **Started:** 2026-02-27T21:49:19Z
- **Completed:** 2026-02-27T21:50:26Z
- **Tasks:** 2
- **Files modified:** 1

## Accomplishments
- Added `,pipe_sla` to the standard worker `-Q` argument (`celery,automation_workflow,pipe_sla`)
- Added `,pipe_sla` to the combined/minimal worker `-Q` argument (`celery,export,automation_workflow,pipe_sla`)
- Restarted the Celery worker — it immediately consumed 2 previously-queued `sla_check_task` entries that had been sitting in the dead queue, and confirmed pickup of a force-triggered task
- Worker startup logs confirm `pipe_sla exchange=pipe_sla(direct) key=pipe_sla` in the `[queues]` section
- All 8 existing SLA sweep tests pass without regression

## Task Commits

Each task was committed atomically:

1. **Task 1: Add pipe_sla to Celery worker -Q arguments** - `81831a5c2` (feat)
2. **Task 2: Restart Celery worker and verify queue consumed** - (runtime verification only, no files modified)

**Plan metadata:** (see final docs commit)

## Files Created/Modified
- `backend/docker/docker-entrypoint.sh` - Added `,pipe_sla` to both `-Q` arguments in the `celery-worker` case block

## Decisions Made
- pipe_sla queue placed on the default worker (not celery-exportworker) — SLA sweeps are background jobs, not user-facing export tasks
- Both branches of the if/else in `celery-worker` case block must always be updated together — any new queue addition must follow this same pattern

## Deviations from Plan
None - plan executed exactly as written.

## Issues Encountered
None — the fix was a precise 2-line change and the worker immediately consumed previously-queued tasks on restart.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- SLA sweep is now fully operational end-to-end: beat enqueues every 5 minutes, worker consumes from pipe_sla, SLAHandler.run_sla_sweep() marks overdue cards and fires SLA automation triggers
- Requirements SLA-03, SLA-04, AUTO-03, AUTO-04 are now satisfied
- Phase 10 is complete

---
*Phase: 10-fix-celery-sla-queue*
*Completed: 2026-02-27*
