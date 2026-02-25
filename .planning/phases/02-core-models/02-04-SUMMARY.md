---
phase: 02-core-models
plan: 04
subsystem: permissions
tags: [rbac, permissions, export-import, operation-types, object-scopes]
dependency_graph:
  requires: [02-03]
  provides: [CARD-02, CARD-03, CARD-04]
  affects: [enterprise-rbac, workspace-export-import, api-authorization]
tech_stack:
  added: []
  patterns:
    - ObjectScopeType hierarchy (Workspace > Pipe > Phase > Card)
    - OperationType with context_scope_name for RBAC enforcement
    - CoreHandler.check_permissions() in views (not handlers)
    - select_related("pipe__workspace") in get_phase/get_card to avoid N+1
    - id_mapping for all relationships in export/import (pipe_phases, pipe_cards, pipe_comments)
key_files:
  created: []
  modified:
    - backend/src/baserow/contrib/pipe/object_scopes.py
    - backend/src/baserow/contrib/pipe/operations.py
    - backend/src/baserow/contrib/pipe/apps.py
    - backend/src/baserow/contrib/pipe/application_types.py
    - backend/src/baserow/contrib/pipe/handler.py
    - backend/src/baserow/contrib/pipe/api/phases/views.py
    - backend/src/baserow/contrib/pipe/api/cards/views.py
    - enterprise/backend/src/baserow_enterprise/role/default_roles.py
decisions:
  - "context_scope_name for list/create phase ops is 'pipe'; for read/update/delete phase ops is 'pipe_phase'"
  - "context_scope_name for list/create card ops is 'pipe_phase'; for card CRUD ops is 'pipe_card'"
  - "Permission checks go in views (not handlers) per Baserow convention"
  - "get_phase() and get_card() updated to select_related pipe__workspace to prevent N+1 in permission checks"
  - "EDITOR role gets all card mutations + phase create/update/reorder but NOT delete phase"
  - "BUILDER role adds delete phase (and delete pipe) on top of EDITOR"
metrics:
  duration: 6 min
  completed_date: "2026-02-25"
  tasks_completed: 3
  files_modified: 8
---

# Phase 2 Plan 4: Permissions, Export/Import, and Enterprise RBAC Summary

**One-liner:** RBAC permission scope hierarchy (Workspace > Pipe > Phase > Card) with full export/import roundtrip and enterprise default role assignments.

## What Was Built

### Task 1: Phase and Card ObjectScopeTypes and OperationTypes

Added `PhaseObjectScopeType` and `CardObjectScopeType` to `object_scopes.py`:
- `PhaseObjectScopeType` (type: `pipe_phase`): parent scope is `pipe`, filters by `pipe__workspace`
- `CardObjectScopeType` (type: `pipe_card`): parent scope is `pipe_phase`, includes `trashed=False` filter

Added 16 new operation types to `operations.py`:
- Phase: `list`, `create`, `read`, `update`, `delete`, `reorder`
- Card: `list`, `create`, `read`, `update`, `delete`, `restore`, `move`, `comment.create`, `comment.list`, `history.read`

All registered in `apps.py ready()`.

### Task 2: Export/Import Serialization and Enterprise Default Roles

Extended `PipeApplicationType` in `application_types.py`:
- `export_serialized()` now includes `phases`, `cards`, `card_comments`, and `card_history`
- `import_serialized()` recreates all entities with `id_mapping` (`pipe_phases`, `pipe_cards`, `pipe_comments`)
- Phase IDs in card history metadata (`phase_id`, `from_phase_id`, `to_phase_id`) are remapped during import
- `Decimal(str(...))` used for card order field (safe currency conversion pattern)

Updated enterprise `default_roles.py` with pipe operation assignments:
- `VIEWER`: read-only (list/read pipes, phases, cards, history)
- `COMMENTER`: VIEWER + list/create card comments
- `EDITOR`: COMMENTER + create/update/delete cards, create/update phases, reorder phases, move cards (no delete phase)
- `BUILDER`: EDITOR + delete phase, delete pipe
- `ADMIN`: inherits BUILDER (all operations)

### Task 3: Permission Checks in API Views

Added `CoreHandler().check_permissions()` to all Phase and Card API view methods:
- `PhaseListView`: `list_pipe_phases` → `ListPhasesOperationType`, `create_pipe_phase` → `CreatePhaseOperationType`
- `PhaseView`: `get_pipe_phase` → `ReadPhaseOperationType`, `update_pipe_phase` → `UpdatePhaseOperationType`, `delete_pipe_phase` → `DeletePhaseOperationType`
- `PhasesOrderView`: `order_pipe_phases` → `ReorderPhasesOperationType`
- `CardListView`: `list_pipe_phase_cards` → `ListCardsOperationType`, `create_pipe_card` → `CreateCardOperationType`
- `CardView`: `get_pipe_card` → `ReadCardOperationType`, `update_pipe_card` → `UpdateCardOperationType`, `delete_pipe_card` → `DeleteCardOperationType`
- `CardMoveView`: `move_pipe_card` → `MoveCardOperationType`
- `CardHistoryView`: `get_pipe_card_history` → `ReadCardHistoryOperationType`
- `CardCommentListView`: `list_pipe_card_comments` → `ListCardCommentsOperationType`, `create_pipe_card_comment` → `CreateCardCommentOperationType`

Also updated `PhaseHandler.get_phase()` and `CardHandler.get_card()` to `select_related("pipe__workspace")` to avoid N+1 queries in permission checks.

## Commits

- `5c5bdba37`: feat(02-04): add PhaseObjectScopeType, CardObjectScopeType and all phase/card operation types
- `38869aeca`: feat(02-04): implement export/import serialization and enterprise default roles for pipe
- `1b3363524`: feat(02-04): wire CoreHandler.check_permissions() into all Phase and Card API views

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed missing `context_scope_name` on new OperationType classes**
- **Found during:** Task 1 verification
- **Issue:** `OperationType` has `context_scope_name` as an `@abstractmethod`, so all concrete classes need it. New phase/card operation types were instantiating as abstract.
- **Fix:** Added intermediate base classes (`PhaseOperationType`, `PhaseCardOperationType`, `CardOperationType`) with appropriate `context_scope_name` values, following the exact same pattern as `AutomationOperationType`/`AutomationWorkflowOperationType`.
- **Files modified:** `backend/src/baserow/contrib/pipe/operations.py`

**2. [Rule 2 - Missing critical functionality] Added `select_related("pipe__workspace")` to `get_phase()` and `get_card()`**
- **Found during:** Task 3 implementation
- **Issue:** Permission checks require `phase.pipe.workspace` / `card.pipe.workspace` — N+1 query without select_related.
- **Fix:** Updated both handler methods to include `"pipe__workspace"` in `select_related`.
- **Files modified:** `backend/src/baserow/contrib/pipe/handler.py`

**3. [Rule 2 - Missing critical functionality] CardListView uses direct Phase queryset instead of PhaseHandler.get_phase**
- **Found during:** Task 3 implementation
- **Issue:** CardListView needed `phase.pipe.workspace` for permission checks but was using `PhaseHandler.get_phase()` which doesn't return 404 with pipe_id ownership check.
- **Fix:** Used `Phase.objects.select_related("pipe", "pipe__workspace").get(pk=phase_id, pipe_id=pipe_id)` directly in CardListView to combine ownership validation and workspace selection in one query.
- **Files modified:** `backend/src/baserow/contrib/pipe/api/cards/views.py`

## Self-Check: PASSED

All files verified present. All commits verified in git log.
