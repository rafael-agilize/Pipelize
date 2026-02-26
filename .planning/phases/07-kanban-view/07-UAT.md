---
status: complete
phase: 07-kanban-view
source: 07-01-SUMMARY.md, 07-02-SUMMARY.md, 07-03-SUMMARY.md
started: 2026-02-26T17:41:00Z
updated: 2026-02-26T17:50:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Sidebar Navigation to Kanban Board
expected: Clicking a pipe in the sidebar navigates to /pipe/<id> and shows the kanban board with phase columns
result: pass

### 2. Kanban Board Renders Phase Columns
expected: Board displays 4 columns (Backlog, In Progress, Review, Done) with correct headers and card counts
result: pass

### 3. Cards Display in Correct Phases
expected: Cards appear in their respective phase columns with title, card number, and SLA badge visible
result: issue
reported: "Cards rendered at full board width (1680px) instead of column width (280px) due to InfiniteScroll position:absolute escaping parent. Fixed by adding position:relative to .phase-column__cards and height to .phase-column"
severity: blocker

### 4. Empty Phase Shows Empty State
expected: "Done" phase (0 cards) shows "No cards in this phase" or similar empty state message
result: pass

### 5. Filter Bar Search
expected: Typing in the search box filters cards across all columns (debounced)
result: issue
reported: "Search input exists and dispatches applyFilters, but typing 'Sprint' still showed all 9 cards — search doesn't actually filter cards"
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
expected: Kanban endpoint respects limit param - returns truncated results but correct total count
result: pass

### 10. API Permission Check
expected: User outside workspace gets 400 error, not 500
result: pass

### 11. Card Hover Preview Popover
expected: Hovering over a card for 500ms shows a popover with card details (title, fields, SLA)
result: pass

### 12. Card Click Opens Detail Panel
expected: Clicking a card opens a slide-in side panel with full card details, fields, and timeline
result: issue
reported: "Panel opens but API calls to /api/pipe/cards/<id>/, /api/pipe/cards/<id>/comments/, /api/pipe/cards/<id>/history/ all return 404. Card detail, comments, and history endpoints may have wrong URL pattern"
severity: major

### 13. Dashboard Pipe Card Navigation
expected: Clicking a pipe card on the dashboard navigates to the kanban board
result: pass

## Summary

total: 13
passed: 10
issues: 3
pending: 0
skipped: 0

## Gaps

- truth: "Cards display within their 280px column boundaries"
  status: failed
  reason: "InfiniteScroll uses position:absolute which escapes parent container when parent lacks position:relative"
  severity: blocker
  test: 3
  root_cause: "PhaseColumn.vue .phase-column__cards missing position:relative; .phase-column using max-height instead of height"
  artifacts:
    - path: "web-frontend/modules/pipe/components/kanban/PhaseColumn.vue"
      issue: "Missing position:relative on .phase-column__cards, max-height instead of height on .phase-column"
  missing:
    - "position:relative on .phase-column__cards"
    - "height instead of max-height on .phase-column"
  debug_session: ""

- truth: "Search input filters cards across columns"
  status: failed
  reason: "Search dispatches applyFilters but cards are not filtered — all 9 cards visible when searching 'Sprint'"
  severity: minor
  test: 5
  root_cause: "KanbanFilterBar search likely sends filter param that backend kanban endpoint doesn't support as text search"
  artifacts:
    - path: "web-frontend/modules/pipe/components/kanban/KanbanFilterBar.vue"
      issue: "Search value may not map to a supported filter__ param"
  missing:
    - "Backend text search support in kanban endpoint or client-side filtering"
  debug_session: ""

- truth: "Card detail panel loads card data, comments, and history"
  status: failed
  reason: "API calls to /api/pipe/cards/<id>/, /api/pipe/cards/<id>/comments/, /api/pipe/cards/<id>/history/ return 404"
  severity: major
  test: 12
  root_cause: "CardDetailPanel service URLs may not match actual backend URL patterns"
  artifacts:
    - path: "web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue"
      issue: "API endpoint URLs returning 404"
    - path: "web-frontend/modules/pipe/services/kanban.js"
      issue: "fetchCardDetail/fetchCardHistory/fetchCardComments URL patterns"
  missing:
    - "Verify and fix API URL patterns in kanban service to match backend routes"
  debug_session: ""
