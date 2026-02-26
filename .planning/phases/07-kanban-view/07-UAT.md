---
status: complete
phase: 07-kanban-view
source: 07-01-SUMMARY.md, 07-02-SUMMARY.md, 07-03-SUMMARY.md
started: 2026-02-26T18:00:00Z
updated: 2026-02-26T18:06:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Sidebar Navigation to Kanban Board
expected: Clicking a pipe in the sidebar navigates to /pipe/<id> and shows the kanban board with phase columns
result: pass

### 2. Kanban Board Renders Phase Columns
expected: Board displays 4 columns (To Do, In Progress, Review, Done) with correct headers and card counts
result: pass

### 3. Cards Display in Correct Phases
expected: Cards appear in their respective phase columns with title, card number, and SLA badge visible within column boundaries (280px)
result: pass

### 4. Empty Phase Shows Populated State
expected: All 4 phases (To Do: 2, In Progress: 2, Review: 1, Done: 1) display cards correctly
result: pass

### 5. Filter Bar Search
expected: Typing in the search box filters cards across all columns (debounced)
result: issue
reported: "Search input sends ?search=Updated to backend but all 6 cards still show. Backend kanban endpoint only handles filter__field_* params, not a 'search' param. Frontend sends search= but backend ignores it."
severity: minor

### 6. Sort Dropdown
expected: Order dropdown allows changing card sort order and cards reorder accordingly
result: pass

### 7. SLA Badge Colors
expected: Cards show green SLA dot for on_time status
result: pass

### 8. Kanban API Endpoint Response
expected: GET /api/pipe/pipe/<id>/kanban/ returns all phases with cards, counts, and SLA summary
result: pass

### 9. API Pagination (limit/offset)
expected: Kanban endpoint respects limit and offset params
result: pass

### 10. Card Hover Preview Popover
expected: Hovering over a card for 500ms shows a popover with card details (title, fields, SLA badge, comments)
result: issue
reported: "Tippy popover DOM exists (data-state=visible) with correct content (title, fields, SLA) but renders with display:none. The .pipe-card__popover-content scoped CSS sets display:none; when tippy moves the element to document.body via appendTo, the Vue scoped data-v-* attribute persists, keeping display:none active. Popover content has 0 width and 0 height."
severity: major

### 11. Card Click Opens Detail Panel
expected: Clicking a card opens a slide-in side panel with full card details, inline-editable fields, and activity timeline
result: issue
reported: "Panel slides in correctly but shows 'Failed to load card details' with Retry button. All 3 API calls return 404: GET /api/pipe/cards/1/ (should be /api/pipe/pipe/cards/1/), GET /api/pipe/cards/1/history/ (should be /api/pipe/pipe/cards/1/history/), GET /api/pipe/cards/1/comments/ (should be /api/pipe/pipe/cards/1/comments/). The kanban.js service is missing the 'pipe/' prefix for card-level endpoints."
severity: blocker

### 12. Drag-Drop Card Between Phases
expected: Drag a card from one column to another, card moves after API confirmation
result: issue
reported: "Not testable in current state — moveCard service URL is /pipe/cards/{id}/move/ but correct URL is /pipe/pipe/cards/{id}/move/. Same URL prefix bug as card detail. Move would return 404."
severity: blocker

## Summary

total: 12
passed: 7
issues: 4
pending: 0
skipped: 0

## Gaps

- truth: "Search input filters cards across columns"
  status: failed
  reason: "Backend kanban endpoint does not handle 'search' query param — only filter__field_* params are processed"
  severity: minor
  test: 5
  root_cause: "PipeKanbanBoardView.get() iterates request.GET for filter__ prefix only (line 99-104); no search/text-search handler exists"
  artifacts:
    - path: "backend/src/baserow/contrib/pipe/api/kanban/views.py"
      issue: "No search param handling — only filter__field_* params processed"
    - path: "web-frontend/modules/pipe/components/kanban/KanbanFilterBar.vue"
      issue: "Sends search= param that backend ignores"
  missing:
    - "Add search param handling in PipeKanbanBoardView to filter cards by title (data__title__icontains)"
  debug_session: ""

- truth: "Hovering over a card for 500ms shows a preview popover with card details"
  status: failed
  reason: "Tippy popover content renders with display:none because scoped CSS persists when element is moved to document.body"
  severity: major
  test: 10
  root_cause: "PipeCardItem.vue line 151-153: .pipe-card__popover-content { display: none } is scoped CSS. When tippy moves the $el to document.body via appendTo, the data-v-* scoped attribute stays, keeping display:none. Fix: use non-scoped :deep() or a global CSS rule for the popover content inside tippy."
  artifacts:
    - path: "web-frontend/modules/pipe/components/kanban/PipeCardItem.vue"
      issue: "Scoped display:none on .pipe-card__popover-content persists when tippy moves element to body"
  missing:
    - "Change .pipe-card__popover-content display:none to use a non-scoped selector or add a global tippy theme override that sets display:block on .tippy-content .card-preview-popover"
  debug_session: ""

- truth: "Card detail panel loads card data, comments, and history"
  status: failed
  reason: "API calls to /api/pipe/cards/{id}/, /api/pipe/cards/{id}/comments/, /api/pipe/cards/{id}/history/ all return 404 — missing pipe/ prefix"
  severity: blocker
  test: 11
  root_cause: "kanban.js service uses /pipe/cards/{id}/ but backend mounts pipe URLs at path('pipe/', include(api_urls)). Correct URL is /pipe/pipe/cards/{id}/. The fetchBoard and fetchMoreForPhase methods work because they already use /pipe/pipe/{pipeId}/... pattern. But fetchCardDetail, updateCard, fetchCardHistory, fetchCardComments, createCardComment, and moveCard all use /pipe/cards/ (missing the second pipe/ prefix)."
  artifacts:
    - path: "web-frontend/modules/pipe/services/kanban.js"
      issue: "Lines 18-45: moveCard, fetchCardDetail, updateCard, fetchCardHistory, fetchCardComments, createCardComment all use /pipe/cards/ instead of /pipe/pipe/cards/"
  missing:
    - "Add pipe/ prefix to all card-level endpoints in kanban.js: /pipe/cards/{id}/ → /pipe/pipe/cards/{id}/"
  debug_session: ""

- truth: "User can drag a card from one phase column to another and the transition succeeds"
  status: failed
  reason: "moveCard service URL /pipe/cards/{id}/move/ returns 404 — same missing pipe/ prefix bug"
  severity: blocker
  test: 12
  root_cause: "Same root cause as card detail 404 — kanban.js line 19 uses /pipe/cards/{cardId}/move/ instead of /pipe/pipe/cards/{cardId}/move/"
  artifacts:
    - path: "web-frontend/modules/pipe/services/kanban.js"
      issue: "Line 19: moveCard URL missing pipe/ prefix"
  missing:
    - "Fix moveCard URL: /pipe/cards/ → /pipe/pipe/cards/"
  debug_session: ""
