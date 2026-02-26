---
phase: 07-kanban-view
plan: "01"
subsystem: backend-api
tags: [kanban, api, permissions, pagination, filtering, migration, tests]
dependency_graph:
  requires: []
  provides:
    - PipeKanbanBoardView at GET /api/pipe/pipe/{pipe_id}/kanban/
    - KanbanCardSerializer, KanbanColumnSerializer, KanbanBoardSerializer
    - pipe_card_kanban_idx composite index
  affects:
    - backend/src/baserow/contrib/pipe/api/urls.py
    - backend/src/baserow/contrib/pipe/models.py
tech_stack:
  added: []
  patterns:
    - Django REST Framework APIView with IsAuthenticated
    - Manual phase iteration for per-phase pagination (Prefetch+slice not supported)
    - ListPhasesOperationType for pipe-level permission check
    - UserNotInWorkspace caught and returned as 400 error
key_files:
  created:
    - backend/src/baserow/contrib/pipe/api/kanban/__init__.py
    - backend/src/baserow/contrib/pipe/api/kanban/serializers.py
    - backend/src/baserow/contrib/pipe/api/kanban/views.py
    - backend/src/baserow/contrib/pipe/api/kanban/urls.py
    - backend/src/baserow/contrib/pipe/migrations/0014_card_kanban_sla_index.py
    - backend/tests/baserow/contrib/pipe/api/__init__.py
    - backend/tests/baserow/contrib/pipe/api/kanban/__init__.py
    - backend/tests/baserow/contrib/pipe/api/kanban/test_kanban_views.py
  modified:
    - backend/src/baserow/contrib/pipe/api/urls.py
    - backend/src/baserow/contrib/pipe/models.py
decisions:
  - "[07-01]: ListPhasesOperationType used for kanban permission check — pipe-scope context, not phase-scope (ListCardsOperationType requires pipe_phase context)"
  - "[07-01]: UserNotInWorkspace caught explicitly in view and returned as 400 — consistent with other pipe views"
  - "[07-01]: Migration numbered 0014 (plan said 0004 — pre-existing migrations 0004-0013 already used)"
metrics:
  duration: 6 min
  tasks_completed: 2
  files_created: 8
  files_modified: 2
  tests_added: 11
  completed_date: "2026-02-26"
---

# Phase 7 Plan 1: Kanban Board API Endpoint Summary

**One-liner:** Kanban board endpoint returns all phases with paginated cards, SLA counts, and per-phase filter/sort support.

## What Was Built

A new `GET /api/pipe/pipe/{pipe_id}/kanban/` endpoint that returns the full board state in a single request — all phases keyed by phase ID, each with card results (paginated), total count, and SLA summary counts (late_count, expired_count).

Key design points:
- **Efficient single endpoint**: Returns all phases in one request instead of N+1 per-phase requests
- **Per-phase pagination**: `limit` and `offset` params apply independently to each phase's card list
- **Filter/sort parity**: `filter__field_*` and `order_by` params work identically to CardListView
- **SLA graceful degradation**: `sla_status` field handled via `_sla_field_exists()` check; all cards on_time → counts are 0

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] ListCardsOperationType has wrong context scope for kanban view**
- **Found during:** Task 1 (first test run)
- **Issue:** `ListCardsOperationType` has `context_scope_name = "pipe_phase"` but the kanban view operates at pipe scope (across all phases), causing `InvalidPermissionContext` exception
- **Fix:** Changed to `ListPhasesOperationType` which has `context_scope_name = "pipe"` — semantically correct since the board lists all phases
- **Files modified:** `backend/src/baserow/contrib/pipe/api/kanban/views.py`
- **Commit:** f765e4c67

**2. [Rule 1 - Bug] UserNotInWorkspace not handled → 500 instead of 400**
- **Found during:** Task 2 (`test_kanban_board_permission_denied`)
- **Issue:** `check_permissions` raises `UserNotInWorkspace` which DRF returns as 500
- **Fix:** Wrapped permission check in try/except to return structured 400 response (consistent with other API patterns)
- **Files modified:** `backend/src/baserow/contrib/pipe/api/kanban/views.py`
- **Commit:** f765e4c67

**3. [Rule 3 - Deviation] Migration numbered 0014, not 0004**
- **Found during:** Task 2 (creating migration)
- **Issue:** Plan specified `0004_card_kanban_sla_index.py` but pre-existing migrations already used 0004-0013
- **Fix:** Migration created as `0014_card_kanban_sla_index.py` with `dependencies = [("pipe", "0013_start_form")]`
- **Commit:** f765e4c67

## Test Coverage

11 tests covering:
- `test_kanban_board_returns_phases_with_cards` — basic grouping with card counts
- `test_kanban_board_respects_limit` — limit param truncates results but preserves count
- `test_kanban_board_respects_offset` — offset param skips cards correctly
- `test_kanban_board_filter` — `filter__field_*` params filter correctly
- `test_kanban_board_order_by` — `order_by` param sorts correctly
- `test_kanban_board_permission_denied` — user outside workspace gets 400
- `test_kanban_board_empty_pipe` — empty phases return count=0
- `test_kanban_board_trashed_cards_excluded` — trashed cards not counted/returned
- `test_kanban_board_sla_counts_zero_when_no_sla_field` — SLA graceful degradation
- `test_kanban_board_pipe_not_found` — 404 for missing pipe
- `test_kanban_board_column_has_required_fields` — column schema validation

## Self-Check: PASSED

All created files exist on disk. Both task commits found in git log.
