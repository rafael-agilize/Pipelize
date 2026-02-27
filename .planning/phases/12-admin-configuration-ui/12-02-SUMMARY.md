---
phase: 12-admin-configuration-ui
plan: "02"
subsystem: frontend
tags:
  - vue
  - kanban
  - phase-rules
  - admin-ui
  - modal
dependency_graph:
  requires:
    - 12-01 (PipeSettingsService with listPhaseRules/createPhaseRule/updatePhaseRule/deletePhaseRule)
    - 04-01 (PhaseRule backend API)
  provides:
    - PhaseRulesModal component with full CRUD for RequiredFieldRule entries
    - Phase column kebab menu with Manage Rules and Delete Phase options
    - rulesPhase state in PipeKanbanBoard for conditional modal rendering
  affects:
    - PhaseColumn (header actions — new kebab menu button)
    - PipeKanbanBoard (new modal wiring, manage-rules event handler)
tech_stack:
  added: []
  patterns:
    - click-outside directive (inline, no global registration needed)
    - drag-to-reorder with HTML5 drag events (frontend-only ordering)
    - click-to-expand inline editing pattern
    - service injection via computed property (PipeSettingsService)
key_files:
  created:
    - web-frontend/modules/pipe/components/kanban/PhaseRulesModal.vue
  modified:
    - web-frontend/modules/pipe/components/kanban/PhaseColumn.vue
    - web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
    - web-frontend/modules/pipe/locales/en.json
decisions:
  - "[12-02]: click-outside directive registered locally in PhaseColumn directives object — no global registration needed for single-use case"
  - "[12-02]: drag-to-reorder is frontend-only (PhaseRule has no order field) — resets on reload, documented in UI comment"
  - "[12-02]: add rule form and inline edit are both within the modal — no nested modals per CONTEXT.md locked decision"
  - "[12-02]: editableFields(rule) includes the rule's own field to allow re-selecting current value without false uniqueness conflict"
metrics:
  duration: 3 min
  completed_date: "2026-02-27T23:20:32Z"
  tasks_completed: 2
  files_modified: 4
requirements_satisfied:
  - SLA-05
  - FORM-01
---

# Phase 12 Plan 02: Phase Rules Modal Summary

Phase Rules management modal with CRUD for RequiredFieldRule entries, accessible from each phase column's kebab menu.

## What Was Built

### Task 1: Phase Rules i18n and PhaseColumn Kebab Menu
Added `phaseRules` and `phaseMenu` i18n key sections to `en.json` covering all strings used in the rules modal and phase header menu. Modified `PhaseColumn.vue` to add a kebab (three-dot) menu button in the header actions area. The menu shows two options: "Manage Rules" (emits `manage-rules` event) and "Delete Phase" (calls `KanbanService.deletePhase`, commits `REMOVE_PHASE`). A local `v-click-outside` directive ensures the dropdown closes when clicking outside.

### Task 2: PhaseRulesModal and PipeKanbanBoard Wiring
Created `PhaseRulesModal.vue` — a full-featured management modal for `RequiredFieldRule` entries on a specific phase. The modal:
- Loads rules via `PipeSettingsService.listPhaseRules()` on mount
- Displays rules as draggable cards with order number, type badge, field name, and direction
- Supports HTML5 drag-to-reorder (frontend-only, no backend order field — resets on reload)
- Click-to-expand inline editing with field selector and direction dropdowns, saved via `updatePhaseRule` PATCH
- Toggle `is_active` inline via checkbox
- Delete rule with immediate removal from list
- Add new rule via inline form (field dropdown excludes fields already in use, direction defaults to forward)
- Empty state with helpful hint text
- Keyboard ESC closes the modal

Updated `PipeKanbanBoard.vue` to add `rulesPhase: null` to data, handle the `manage-rules` event from `PhaseColumn`, and conditionally render `PhaseRulesModal` when `rulesPhase` is set.

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check

Files created/modified:
- `web-frontend/modules/pipe/components/kanban/PhaseRulesModal.vue` — created
- `web-frontend/modules/pipe/components/kanban/PhaseColumn.vue` — modified
- `web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue` — modified
- `web-frontend/modules/pipe/locales/en.json` — modified

Commits:
- `d75d678ed` — feat(12-02): add phase menu kebab button with Manage Rules and Delete Phase
- `eba7e7a2f` — feat(12-02): create PhaseRulesModal and wire into PipeKanbanBoard

## Self-Check: PASSED
