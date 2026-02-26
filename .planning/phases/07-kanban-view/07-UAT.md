---
status: complete
phase: 07-kanban-view
source: 07-01-SUMMARY.md, 07-02-SUMMARY.md, 07-03-SUMMARY.md, 07-04-SUMMARY.md
started: 2026-02-26T19:01:00Z
updated: 2026-02-26T19:08:00Z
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
expected: Cards appear in their respective phase columns with title, card number, and SLA badge visible
result: pass

### 4. Filter Bar Search
expected: Typing in the search box filters cards across all columns (debounced)
result: pass

### 5. Sort Dropdown
expected: Order dropdown allows changing card sort order and cards reorder accordingly
result: pass

### 6. SLA Badge Colors
expected: Cards show green SLA dot for on_time status
result: pass

### 7. Kanban API Endpoint Response
expected: GET /api/pipe/pipe/<id>/kanban/ returns all phases with cards, counts, and SLA summary
result: pass

### 8. API Pagination (limit/offset)
expected: Kanban endpoint respects limit and offset params per phase
result: pass

### 9. Card Hover Preview Popover
expected: Hovering over a card for 500ms shows a popover with card details (title, fields, SLA badge, comments)
result: pass

### 10. Card Click Opens Detail Panel
expected: Clicking a card opens a slide-in side panel with full card details, inline-editable fields, and activity timeline
result: pass

### 11. Card Detail Panel Inline Editing
expected: Clicking a field in the detail panel opens an inline editor, saving updates the card via API
result: pass

### 12. Card Detail Timeline (History + Comments)
expected: Detail panel shows unified activity timeline with history entries and comments, newest first
result: pass

### 13. Drag-Drop Card Between Phases (API)
expected: Move card API transitions card to target phase and board reflects the change
result: pass

## Summary

total: 13
passed: 13
issues: 0
pending: 0
skipped: 0

## Gaps

[none]
