---
phase: 09-fix-rule-modal-search
plan: "01"
subsystem: frontend-kanban
tags: [bug-fix, ux, rule-modal, kanban]
dependency_graph:
  requires: []
  provides: [working-rule-fill-modal]
  affects: [PipeKanbanBoard, RuleFillModal]
tech_stack:
  added: []
  patterns: [spread-pattern-vue3-reactivity, partial-save-on-cancel]
key_files:
  created: []
  modified:
    - web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
    - web-frontend/modules/pipe/components/kanban/RuleFillModal.vue
decisions:
  - "cancelAndSave triggered by cancel button, backdrop click, and ESC — consistent partial-save behavior on all dismiss paths"
  - "UPDATE_CARD_IN_STACK mutation does not exist; board refreshes on next fetch after partial cancel save — silent API call without Vuex commit"
  - "validateField uses spread pattern { ...fieldErrors, [key]: value } for guaranteed Vue 3 reactivity on dynamic keys"
metrics:
  duration: 89s
  completed: "2026-02-27"
  tasks: 2
  files_modified: 2
---

# Phase 09 Plan 01: Fix Rule Modal Key Mismatch and UX Enhancements Summary

**One-liner:** Fixed `failed_rules` key mismatch and added blur validation with partial-save cancel to rule fill modal.

## What Was Built

The rule violation modal was broken because the frontend read `missing_fields` from the backend error response but the backend actually sends `failed_rules`. This caused the modal to always show zero fields, making blocked card moves impossible to complete. Additionally, card data lookups used `field_${id}` template strings and integer keys instead of the correct `String(field_id)` string keys matching backend storage format.

This plan fixed all key mismatches and added the CONTEXT.md-locked UX enhancements.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Fix failed_rules key mismatch | c5f249e28 | PipeKanbanBoard.vue, RuleFillModal.vue |
| 2 | Add blur validation, partial save, error CSS | c435786dc | RuleFillModal.vue |

## Changes Made

### Task 1 — Key Mismatch Fixes

**PipeKanbanBoard.vue (line 286):**
- `error?.response?.data?.missing_fields` → `error?.response?.data?.failed_rules`

**RuleFillModal.vue:**
1. `initFieldValues()`: `card?.data?.[field_${field.field_id}]` / `card?.data?.[field.field_id]` → `card?.data?.[String(field.field_id)]`
2. `submit() patchData`: `patchData[field.field_id]` → `patchData[String(field.field_id)]`
3. `submit() retry path`: `err?.response?.data?.missing_fields` → `err?.response?.data?.failed_rules`

### Task 2 — UX Enhancements

**RuleFillModal.vue template:**
- Input gets `@blur="validateField(field.field_id)"` handler
- Input gets `:class="{ 'rule-fill-modal__field-input--error': fieldErrors[field.field_id] }"`
- Cancel button, backdrop, and ESC all call `cancelAndSave` instead of `$emit('close')`

**RuleFillModal.vue methods:**
- `validateField(fieldId)`: Shows/clears error using spread pattern for Vue 3 reactivity
- `cancelAndSave()`: PATCHes non-empty field values before emitting close (partial save)

**RuleFillModal.vue styles:**
- `.rule-fill-modal__field-input--error`: Red border (#ef4444)
- `.rule-fill-modal__field-input--error:focus`: Red border + red glow shadow

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical Functionality] ESC key and backdrop also trigger cancelAndSave**
- **Found during:** Task 2
- **Issue:** Plan only specified cancel button to call cancelAndSave, but ESC key handler and backdrop click still called `$emit('close')` directly, bypassing partial save
- **Fix:** Updated `@keydown.esc` directive on root element, backdrop `@click`, and `onKeyDown` method to all call `cancelAndSave`
- **Files modified:** web-frontend/modules/pipe/components/kanban/RuleFillModal.vue
- **Commit:** c435786dc

**2. [Rule 1 - Bug] UPDATE_CARD_IN_STACK mutation does not exist**
- **Found during:** Task 2
- **Issue:** Plan noted this mutation may not exist — confirmed it doesn't; only `UPDATE_CARD` and `MOVE_CARD_BETWEEN_PHASES` exist
- **Fix:** Skipped Vuex commit per plan's fallback instruction — board refreshes on next fetch
- **Files modified:** None (code path removed)
- **Commit:** c435786dc

## Self-Check: PASSED

- FOUND: web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
- FOUND: web-frontend/modules/pipe/components/kanban/RuleFillModal.vue
- FOUND commit: c5f249e28 (Task 1)
- FOUND commit: c435786dc (Task 2)
