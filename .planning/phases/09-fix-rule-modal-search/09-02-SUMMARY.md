---
phase: 09-fix-rule-modal-search
plan: "02"
subsystem: kanban-search-drop-hints
tags: [backend, frontend, search, drag-drop, phase-rules]
dependency_graph:
  requires: []
  provides: [multi-field-kanban-search, phase-rule-drop-hints]
  affects: [PipeKanbanBoardView, PhaseColumn, kanban-store]
tech_stack:
  added: []
  patterns: [Django Q() OR search, Vuex state propagation, CSS drop zone hints]
key_files:
  created: []
  modified:
    - backend/src/baserow/contrib/pipe/api/kanban/views.py
    - web-frontend/modules/pipe/store/kanban.js
    - web-frontend/modules/pipe/components/kanban/PhaseColumn.vue
decisions:
  - TEXT_FIELD_TYPES = (text, email, url, phone, cpf, cnpj) — all store string values in JSONField, searchable via icontains
  - Pure CSS amber border approach for drop zone hint (no emoji, no locale key) — consistent with existing drop-valid/drop-source visual language
  - pipe_fields fetched once early in view and reused at bottom — eliminates duplicate DB query
  - Empty Q() OR built dynamically using phase field IDs — matches card data structure where keys are str(field.id)
metrics:
  duration: 2 min
  completed: 2026-02-26
  completed_tasks: 2
  total_tasks: 2
  files_modified: 3
---

# Phase 09 Plan 02: Fix Kanban Search and Drop Zone Hints Summary

Multi-field OR search using dynamic field IDs across text-type PipeFields, plus amber border drop zone hints for rule-guarded phase columns during card drag.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Fix backend search to use dynamic field IDs and add has_rules per phase | 131d43d75 | views.py |
| 2 | Add drop zone rule hints to PhaseColumn and wire has_rules through store | 813087832 | kanban.js, PhaseColumn.vue |

## What Was Built

**Task 1 — Backend search fix:**
- Removed broken `data__title__icontains` filter (card data uses numeric-string keys like `"42"`, never literal `"title"`)
- Added multi-field OR search using `Q()` across all text-type fields: text, email, url, phone, cpf, cnpj
- Each field contributes `Q(**{f"data__{f.id}__icontains": search})` to the OR chain
- When no text fields exist, returns `base_card_qs.none()` (empty results as specified)
- Added `has_rules` boolean per phase via `PhaseRule.objects.filter(phase=phase, is_active=True).count()`
- `pipe_fields` fetched once early and reused at bottom (no duplicate DB query)

**Task 2 — Frontend drop zone hints:**
- `kanban.js`: added `has_rules: col.has_rules || false` to phase objects in `fetchBoard`
- `PhaseColumn.vue`: added `hasRules` computed (`phase.has_rules === true`)
- `PhaseColumn.vue`: added `isDropZoneWithRules` computed (`isDragging && hasRules && !isSourceColumn`)
- `PhaseColumn.vue`: bound `phase-column--has-rules-drop` CSS class
- `PhaseColumn.vue`: added amber CSS rule — `border-color: #f59e0b; box-shadow: inset 0 0 0 2px rgba(245, 158, 11, 0.25)`

## Deviations from Plan

None - plan executed exactly as written.

## Self-Check: PASSED

Files verified:
- FOUND: backend/src/baserow/contrib/pipe/api/kanban/views.py
- FOUND: web-frontend/modules/pipe/store/kanban.js
- FOUND: web-frontend/modules/pipe/components/kanban/PhaseColumn.vue

Commits verified:
- FOUND: 131d43d75 (fix backend search + has_rules)
- FOUND: 813087832 (frontend drop zone hints)

Verification criteria:
- `data__title__icontains` appears only in a comment (line 113) — not in executable code
- Dynamic field ID pattern `data__{f.id}__icontains` present
- `has_rules` in backend response
- `has_rules` in Vuex store phase objects
- `has-rules-drop` CSS class and computed in PhaseColumn
