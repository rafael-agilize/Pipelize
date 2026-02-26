---
phase: 07-kanban-view
plan: "04"
subsystem: kanban
tags: [bug-fix, api-url, css, search, uat-closure]
dependency_graph:
  requires: ["07-03"]
  provides: ["UAT issues #5 #10 #11 #12 resolved"]
  affects: ["kanban card detail", "drag-drop", "hover popover", "search filter"]
tech_stack:
  added: []
  patterns:
    - "Global CSS override for scoped-CSS + tippy.js appendTo conflict"
    - "Django JSONField icontains lookup for search"
key_files:
  modified:
    - web-frontend/modules/pipe/services/kanban.js
    - web-frontend/modules/pipe/components/kanban/PipeCardItem.vue
    - backend/src/baserow/contrib/pipe/api/kanban/views.py
decisions:
  - "Keep scoped display:none rule intact — it is needed to hide popover content from normal card DOM; only override when inside tippy via global selector"
  - "data__title__icontains used for search — Django JSONField supports nested key lookups with standard field lookups"
metrics:
  duration_minutes: 2
  completed_date: "2026-02-26"
  tasks_completed: 2
  files_modified: 3
---

# Phase 7 Plan 04: UAT Bug Fixes Summary

**One-liner:** Fixed 4 UAT blockers — card-level API URL prefix, tippy popover CSS visibility, and backend title search filter.

## What Was Built

This plan closed 4 UAT issues identified during Phase 7 UAT testing:
- **Issues #11 and #12 (blocker):** Card detail panel and drag-drop both resulted in 404 errors because 6 card-level API endpoints in `kanban.js` used `/pipe/cards/{id}/` but the backend mounts at `path("pipe/", ...)`, requiring `/pipe/pipe/cards/{id}/`
- **Issue #10 (major):** Hover popover content was invisible — scoped CSS `display: none` persisted when tippy moved the element to `document.body` via `appendTo`, because Vue scoped data-v-* attributes travel with the element
- **Issue #5 (minor):** Search input in KanbanFilterBar sent `?search=term` but backend had no handler for it

## Tasks Completed

| Task | Name | Commit | Files Modified |
|------|------|--------|----------------|
| 1 | Fix card-level API URLs and popover CSS visibility | 441cafe42 | kanban.js, PipeCardItem.vue |
| 2 | Add search param handling to PipeKanbanBoardView | edf4e53df | views.py |

## Changes Made

### Task 1: kanban.js URL prefix fix

All 6 card-level endpoints changed from `/pipe/cards/{id}/` to `/pipe/pipe/cards/{id}/`:
- `moveCard` — POST to `/pipe/pipe/cards/${cardId}/move/`
- `fetchCardDetail` — GET `/pipe/pipe/cards/${cardId}/`
- `updateCard` — PATCH `/pipe/pipe/cards/${cardId}/`
- `fetchCardHistory` — GET `/pipe/pipe/cards/${cardId}/history/`
- `fetchCardComments` — GET `/pipe/pipe/cards/${cardId}/comments/`
- `createCardComment` — POST `/pipe/pipe/cards/${cardId}/comments/`

The board-level endpoints (`fetchBoard`, `fetchMoreForPhase`) already used the correct `/pipe/pipe/` prefix.

### Task 1: PipeCardItem.vue popover CSS fix

Added a global CSS rule in the existing non-scoped `<style>` block:

```css
/* Override scoped display:none when tippy moves popover to body */
.tippy-box[data-theme~='card-preview'] .pipe-card__popover-content {
  display: block;
}
```

The scoped `display: none` rule is preserved — it hides the popover from the card's normal DOM. The global rule overrides it only when the element is inside a tippy box (i.e., after tippy moves it to `document.body`).

### Task 2: Backend search filter

Added search param handling in `PipeKanbanBoardView.get()` between the filter__field_* loop and the order_by validation:

```python
search = request.GET.get("search", "").strip()
if search:
    base_card_qs = base_card_qs.filter(data__title__icontains=search)
```

Empty/whitespace-only search strings are skipped (show all cards). The `data__title__icontains` lookup uses Django's JSONField nested key lookup support for case-insensitive matching.

## Verification Results

1. kanban.js has exactly 6 occurrences of `/pipe/pipe/cards/` — PASS
2. Zero remaining solo `/pipe/cards/${` backtick patterns — PASS
3. PipeCardItem.vue global style block contains `.tippy-box[data-theme~='card-preview'] .pipe-card__popover-content { display: block; }` — PASS
4. `data__title__icontains` present in views.py — PASS

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check: PASSED

Files verified:
- `web-frontend/modules/pipe/services/kanban.js` — EXISTS, 6 card endpoints with correct prefix
- `web-frontend/modules/pipe/components/kanban/PipeCardItem.vue` — EXISTS, global CSS override at line 244
- `backend/src/baserow/contrib/pipe/api/kanban/views.py` — EXISTS, search filter at lines 106-109

Commits verified:
- `441cafe42` — FOUND (fix(07-04): correct card-level API URL prefix and popover CSS visibility)
- `edf4e53df` — FOUND (fix(07-04): add search param handling to PipeKanbanBoardView)
