---
status: complete
phase: 09-fix-rule-modal-search
source: 09-01-SUMMARY.md, 09-02-SUMMARY.md
started: 2026-02-26T22:00:00Z
updated: 2026-02-27T01:05:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Rule Fill Modal Shows Fields on Blocked Move
expected: When dragging a card to a phase with active rules, the Rule Fill Modal appears showing the required fields from `failed_rules`.
result: pass

### 2. Field Values Pre-Populated from Card Data
expected: When the Rule Fill Modal opens, fields that already have values in the card data are pre-populated (using string key lookup matching backend format).
result: pass

### 3. Blur Validation on Required Fields
expected: When focusing then leaving an empty required field (blur), a red border (#ef4444) appears around that input. Filling the field and blurring again removes the red border.
result: pass

### 4. Partial Save on Cancel
expected: Clicking Cancel, pressing ESC, or clicking the backdrop saves any non-empty field values via PATCH before closing the modal.
result: pass

### 5. Kanban Search Across Multiple Fields
expected: Typing in the search bar filters cards by matching across all text-type fields (text, email, url, phone, cpf, cnpj) using OR logic. Results update to show only matching cards.
result: issue
reported: "Search returned 0 results for 'Rafael' despite cards having matching Title and Nome Completo values. Django JSONField treats numeric path segments as array indices (data ->> 16) instead of string object keys (data ->> '16')."
severity: blocker
fix_applied: "Replaced Q(**{f'data__{f.id}__icontains': search}) with RawSQL('(data ->> %s)', [str(f.id)]) to force string key lookup in PostgreSQL. Verified fix: search now correctly finds cards matching across all text-type fields."

### 6. Drop Zone Amber Hint on Rule-Guarded Phases
expected: While dragging a card, phase columns that have active rules show an amber border (#f59e0b) with inner glow, indicating rules will apply. The source column does not show this hint.
result: pass

## Summary

total: 6
passed: 5
issues: 1
pending: 0
skipped: 0

## Bugs Found & Fixed During UAT

### Bug 1: KanbanColumnSerializer missing `has_rules` field
- **Symptom:** Backend computed `has_rules` per phase but serializer stripped it (returned `None`)
- **Root cause:** `KanbanColumnSerializer` did not include `has_rules = serializers.BooleanField(default=False)`
- **Fix:** Added `has_rules` field to `KanbanColumnSerializer` in `backend/src/baserow/contrib/pipe/api/kanban/serializers.py`

### Bug 2: Search broken — Django JSONField numeric key treated as array index
- **Symptom:** Searching "Rafael" returned 0 results despite matching cards
- **Root cause:** `Q(**{f"data__{f.id}__icontains": search})` generates `data ->> 16` (PostgreSQL array index) instead of `data ->> '16'` (object key lookup). Card data uses string keys.
- **Fix:** Replaced with `RawSQL("(data ->> %s)", [str(f.id)], output_field=CharField())` annotation + filter, which correctly emits parameterized string key lookup.
- **File:** `backend/src/baserow/contrib/pipe/api/kanban/views.py`

## Gaps

- truth: "Search filters cards across all text-type fields using OR logic"
  status: fixed
  reason: "Django JSONField numeric key lookup treated as array index instead of object key"
  severity: blocker
  test: 5
  root_cause: "Q(**{f'data__{f.id}__icontains': search}) generates SQL 'data ->> 16' (array index) instead of 'data ->> '16'' (object key)"
  artifacts:
    - path: "backend/src/baserow/contrib/pipe/api/kanban/views.py"
      issue: "Numeric field IDs misinterpreted by Django JSONField ORM"
  missing:
    - "Use RawSQL with parameterized string keys for JSONField object key lookups"
  debug_session: ""
