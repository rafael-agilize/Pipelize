---
status: complete
phase: 02-core-models
source: 02-01-SUMMARY.md, 02-02-SUMMARY.md, 02-03-SUMMARY.md, 02-04-SUMMARY.md
started: 2026-02-25T23:59:00Z
updated: 2026-02-26T02:10:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Default Phases on New Pipe
expected: When creating a new Pipe application, three default phases are automatically created: "To Do", "In Progress", "Done". The "Done" phase has is_done_phase=true.
result: pass

### 2. Phase CRUD via API
expected: POST to create a new phase in a pipe returns the phase with name, order, and color. GET lists all phases ordered. PATCH updates phase name/color. DELETE removes an empty phase (returns 204).
result: pass

### 3. Phase Reorder
expected: POST to the phases order endpoint with a list of phase IDs reorders them. Subsequent GET returns phases in the new order.
result: pass

### 4. Single Done-Phase Enforcement
expected: When updating a phase to set is_done_phase=true, any previously marked done-phase is automatically unset. Only one phase per pipe can be the done phase.
result: pass

### 5. Card Create with Sequential Numbering
expected: POST to create a card in a phase returns a card with an auto-incremented card_number (e.g., 1, 2, 3). Each card in the same pipe gets a unique sequential number.
result: pass

### 6. Card CRUD via API
expected: GET retrieves a card with its data, card_number, current_phase. PATCH updates card data fields (partial merge preserving existing keys). Card list endpoint returns all non-trashed cards in a phase.
result: pass

### 7. Card Move Between Phases
expected: POST to the card move endpoint with a target phase_id transitions the card. The card's current_phase updates and a phase history audit entry is created.
result: pass

### 8. Card Phase History
expected: GET card history returns an ordered list of audit entries showing phase transitions, field edits, and other card lifecycle events.
result: pass

### 9. Card Comments with Threading
expected: POST a comment on a card creates a top-level comment. POST with parent_id creates a reply. Attempting to reply to a reply returns ERROR_NESTED_REPLY_NOT_ALLOWED (one-level threading only).
result: pass

### 10. Card Soft-Delete and Restore
expected: DELETE a card soft-deletes it (moves to trash). The card disappears from card list. Restoring from trash brings it back to the same phase.
result: issue
reported: "Card soft-delete works (204, card disappears from list and GET returns 404). But restoring via /api/trash/restore/ fails with AttributeError: type object 'Card' has no attribute 'trash'. The Card model is missing TrashableModelMixin in its base classes - it has a manual trashed BooleanField but not the mixin that provides the trash/objects_and_trash managers needed by the Baserow trash restore system."
severity: blocker

### 11. Card List Filter and Sort
expected: GET cards with filter__field_<id>=value filters by JSONField data. order_by=-card_number sorts results descending.
result: pass

### 12. Permission Enforcement on Endpoints
expected: API calls without proper authentication return 401/error. Unauthenticated requests return "Authentication credentials were not provided". Invalid tokens return ERROR_INVALID_ACCESS_TOKEN.
result: pass

### 13. WebSocket Broadcasts
expected: PipePageType registered in page_registry with pipe_id parameter. All 10 signal receivers connected: phase_created, phase_updated, phase_deleted, phases_reordered, card_created, card_updated, card_phase_changed, card_deleted, card_restored, comment_created.
result: pass

### 14. Export/Import Roundtrip
expected: Exporting a pipe application includes all phases, cards, comments, and history with correct structure. Export produces keys: description, id, name, order, type, phases, cards, next_card_number, card_comments, card_history.
result: pass

## Summary

total: 14
passed: 13
issues: 1
pending: 0
skipped: 0

## Gaps

- truth: "Card can be restored from trash back to its original phase"
  status: failed
  reason: "Card soft-delete works but restore via /api/trash/restore/ fails with AttributeError: type object 'Card' has no attribute 'trash'. Card model missing TrashableModelMixin."
  severity: blocker
  test: 10
  root_cause: "Card model in models.py inherits from (CreatedAndUpdatedOnMixin, HierarchicalModelMixin, models.Model) but is missing TrashableModelMixin. It has a manual trashed=BooleanField but lacks the trash and objects_and_trash managers that TrashableModelMixin provides. The Baserow trash system's restore() method calls Card.trash.filter() which doesn't exist."
  artifacts:
    - path: "backend/src/baserow/contrib/pipe/models.py"
      issue: "Card class missing TrashableModelMixin in base classes (line 43)"
  missing:
    - "Add TrashableModelMixin to Card model base classes"
    - "Remove manual trashed=BooleanField (provided by mixin)"
    - "Create migration for model change if needed"
  debug_session: ""
