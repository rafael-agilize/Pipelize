---
phase: 02-core-models
plan: 01
subsystem: api
tags: [django, baserow, phase-model, orderable-mixin, rest-api, websocket, signals, migration]

# Dependency graph
requires:
  - "01-01: Pipe model and PipeApplicationType scaffold"
provides:
  - "Phase Django model with OrderableMixin, is_done_phase flag, field_visibility JSONField"
  - "PhaseHandler with create, update, delete, reorder, get_phase methods"
  - "Phase REST API: PhaseListView, PhaseView, PhasesOrderView"
  - "WebSocket PipePageType registered in page_registry"
  - "WS signal receivers for phase lifecycle events (on_commit pattern)"
  - "Default phase creation (To Do, In Progress, Done) via init_application hook"
  - "Pipe.next_card_number counter field for plan 02-02 sequential card numbering"
affects:
  - "02-02: Card model (depends on Phase FK and Pipe.next_card_number)"
  - "All subsequent plans that add Phase-related functionality"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "OrderableMixin pattern: Phase.get_highest_order_of_queryset + Phase.order_objects for orderable child models"
    - "HierarchicalModelMixin pattern: get_parent() returns pipe for trash system traversal"
    - "init_application hook: PipeApplicationType.init_application() calls PhaseHandler.create_default_phases()"
    - "WS broadcast pattern: transaction.on_commit(send_ws_message) prevents phantom signals on rollback"
    - "Single done-phase enforcement: update_phase unsets previous is_done_phase before setting new one"
    - "ImportError guard: delete_phase guards Card import for pre-plan-02-02 compatibility"

key-files:
  created:
    - "backend/src/baserow/contrib/pipe/signals.py"
    - "backend/src/baserow/contrib/pipe/handler.py"
    - "backend/src/baserow/contrib/pipe/migrations/0002_phase.py"
    - "backend/src/baserow/contrib/pipe/api/phases/__init__.py"
    - "backend/src/baserow/contrib/pipe/api/phases/serializers.py"
    - "backend/src/baserow/contrib/pipe/api/phases/views.py"
    - "backend/src/baserow/contrib/pipe/api/phases/errors.py"
    - "backend/src/baserow/contrib/pipe/ws/__init__.py"
    - "backend/src/baserow/contrib/pipe/ws/pages.py"
    - "backend/src/baserow/contrib/pipe/ws/signals.py"
  modified:
    - "backend/src/baserow/contrib/pipe/models.py - added Phase model and Pipe.next_card_number field"
    - "backend/src/baserow/contrib/pipe/exceptions.py - added PhaseNotEmptyError and PhaseNotFoundError"
    - "backend/src/baserow/contrib/pipe/api/urls.py - registered 3 phase URL patterns"
    - "backend/src/baserow/contrib/pipe/application_types.py - added init_application hook"
    - "backend/src/baserow/contrib/pipe/apps.py - registered PipePageType and imported ws/signals"

key-decisions:
  - "Removed unique_together on (pipe, order) to avoid bulk-update conflicts during phase reordering via OrderableMixin.order_objects()"
  - "PipePageType uses pipe_id as the WebSocket group key — all phase and card events for a pipe go to the same group"
  - "delete_phase guards Card import with try/except ImportError for compatibility before plan 02-02 lands"
  - "create_default_phases uses three separate Phase.objects.create() calls inside one atomic block to fire phase_created signal per phase"
  - "update_phase uses None-check (not boolean falsy) to distinguish between 'not provided' and 'explicitly set to False'"

# Metrics
duration: 4min
completed: 2026-02-25
---

# Phase 2 Plan 1: Phase Model, Handler, and REST API Summary

**Phase model with OrderableMixin and REST API for CRUD, reorder, and WebSocket broadcast**

## Performance

- **Duration:** 4 min
- **Started:** 2026-02-25T23:25:35Z
- **Completed:** 2026-02-25T23:29:43Z
- **Tasks:** 2
- **Files modified:** 15

## Accomplishments

- `Phase` model with `OrderableMixin`, `HierarchicalModelMixin`, FK to Pipe, `is_done_phase` flag, `field_visibility` JSONField
- `Pipe.next_card_number` counter field added (migration 0002) for sequential card numbering in plan 02-02
- `PhaseHandler` with full CRUD: create, update, delete, reorder, get_phase methods
- `create_default_phases` creates "To Do", "In Progress", "Done" phases for every new pipe via `PipeApplicationType.init_application()`
- `update_phase` enforces single-done-phase-per-pipe constraint (unsets previous before setting new)
- `delete_phase` raises `PhaseNotEmptyError` when cards exist (guards Card import with `ImportError` for pre-02-02 compatibility)
- Phase REST API: `PhaseListView` (GET/POST), `PhaseView` (GET/PATCH/DELETE), `PhasesOrderView` (POST)
- `PipePageType` registered in `page_registry` with `pipe_id` as group key
- WebSocket signal receivers for `phase_created`, `phase_updated`, `phase_deleted`, `phases_reordered` — all use `transaction.on_commit`

## Task Commits

Each task was committed atomically:

1. **Task 1: Phase model, signals, and migration** - `36e02026c` (feat)
2. **Task 2: PhaseHandler, Phase REST API, and WebSocket signals** - `4396ad58b` (feat)

**Plan metadata:** `[pending]` (docs: complete plan)

## Files Created/Modified

- `backend/src/baserow/contrib/pipe/models.py` - Phase model added; Pipe.next_card_number field added
- `backend/src/baserow/contrib/pipe/signals.py` - Django signals: phase_created, phase_updated, phase_deleted, phases_reordered
- `backend/src/baserow/contrib/pipe/exceptions.py` - PhaseNotEmptyError and PhaseNotFoundError added
- `backend/src/baserow/contrib/pipe/migrations/0002_phase.py` - Creates pipe_phase table and adds next_card_number to pipe
- `backend/src/baserow/contrib/pipe/handler.py` - PhaseHandler with full CRUD and reorder methods
- `backend/src/baserow/contrib/pipe/api/phases/serializers.py` - PhaseSerializer, CreatePhaseSerializer, UpdatePhaseSerializer, OrderPhasesSerializer
- `backend/src/baserow/contrib/pipe/api/phases/views.py` - PhaseListView, PhaseView, PhasesOrderView
- `backend/src/baserow/contrib/pipe/api/phases/errors.py` - ERROR_PHASE_NOT_FOUND, ERROR_PHASE_NOT_EMPTY
- `backend/src/baserow/contrib/pipe/api/urls.py` - Registered 3 phase URL patterns
- `backend/src/baserow/contrib/pipe/application_types.py` - init_application hook calling create_default_phases
- `backend/src/baserow/contrib/pipe/apps.py` - Registered PipePageType and imported ws/signals
- `backend/src/baserow/contrib/pipe/ws/pages.py` - PipePageType WebSocket page type
- `backend/src/baserow/contrib/pipe/ws/signals.py` - WS signal receivers using transaction.on_commit

## Decisions Made

- Removed `unique_together` on `(pipe, order)` — `OrderableMixin.order_objects()` does a bulk `Case/When` UPDATE that would violate uniqueness for intermediate states
- `PipePageType` uses `pipe_id` as the group key — mirrors `TablePageType`; all phase events broadcast to the entire pipe group
- Card import guarded with `try/except ImportError` in `delete_phase` so Phase 2 Plan 1 can be merged before Plan 2
- `create_default_phases` fires `phase_created` signal per phase so WS clients receive individual phase notifications
- `update_phase` uses explicit `None` checks (not `if value:`) to distinguish "not provided" from "set to False/empty"

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Removed unique_together on (pipe, order)**
- **Found during:** Task 1 — analyzing `OrderableMixin.order_objects()` implementation
- **Issue:** The mixin uses a single bulk `Case/When` UPDATE to reassign all order values atomically. A `unique_together` constraint on `(pipe, order)` would cause `IntegrityError` as intermediate values temporarily collide during the bulk update
- **Fix:** Omitted `unique_together` from Phase.Meta — same approach used by Table model (no unique constraint on order field)
- **Files modified:** `backend/src/baserow/contrib/pipe/models.py`
- **Commit:** 36e02026c

**2. [Rule 2 - Missing critical functionality] Added errors.py for API error constants**
- **Found during:** Task 2 — views needed `ERROR_PHASE_NOT_FOUND` and `ERROR_PHASE_NOT_EMPTY` constants
- **Issue:** Plan listed views needing `@map_exceptions` but did not explicitly include an errors.py file
- **Fix:** Created `api/phases/errors.py` following the Baserow pattern from `dashboard/api/widgets/errors.py`
- **Files modified:** `backend/src/baserow/contrib/pipe/api/phases/errors.py` (new file)
- **Commit:** 4396ad58b

**3. [Rule 2 - Missing critical functionality] Added ws/pages.py with PipePageType**
- **Found during:** Task 2 — ws/signals.py requires `page_registry.get("pipe")` to exist
- **Issue:** Plan mentioned registering in apps.py or using existing page type but the "pipe" PageType did not exist
- **Fix:** Created `ws/pages.py` with `PipePageType` following `DashboardPageType` pattern; registered in `apps.py`
- **Files modified:** `backend/src/baserow/contrib/pipe/ws/pages.py` (new file), `backend/src/baserow/contrib/pipe/apps.py`
- **Commit:** 4396ad58b

## Issues Encountered

None beyond the auto-fixed deviations above.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- Phase model and PhaseHandler complete — Plan 02-02 (Card model) can proceed with `current_phase` FK and use `Pipe.next_card_number` counter
- WS infrastructure ready — Card ws/signals.py can reuse the same `PipePageType` group for card events
- Default phase creation tested and working — new pipes will have 3 phases automatically

## Self-Check: PASSED

All 14 key files exist. All 2 task commits verified in git log.

---
*Phase: 02-core-models*
*Completed: 2026-02-25*
