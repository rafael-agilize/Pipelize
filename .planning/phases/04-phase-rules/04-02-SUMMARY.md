---
phase: 04-phase-rules
plan: "02"
subsystem: phase-rules
tags: [rule-enforcement, card-transition, field-visibility, serializer, service-layer]
dependency_graph:
  requires:
    - 04-01 (PhaseRuleHandler.validate_exit_rules)
    - 02-02 (CardService.transition_card)
    - 02-01 (Phase.field_visibility model field)
  provides:
    - CardService.transition_card() with rule validation inside locked transaction
    - Skip-phase enforcement via _get_intermediate_phases()
    - PhaseRuleViolationError HTTP 400 response with structured failed_rules payload
    - Phase PATCH endpoint with field_visibility contradiction guard
    - CardSerializer.to_representation() phase visibility filtering
  affects:
    - All card move API calls (now enforce exit rules)
    - Phase PATCH endpoint (now validates hidden+required contradiction)
    - Card detail API (now filters hidden fields from data dict)
tech_stack:
  added: []
  patterns:
    - validate_exit_rules() called inside select_for_update transaction (race-condition safe)
    - Skip-phase enforcement via intermediate phase query
    - Serializer context injection for cross-model validation
    - to_representation() override for conditional field filtering
key_files:
  created: []
  modified:
    - backend/src/baserow/contrib/pipe/service.py
    - backend/src/baserow/contrib/pipe/api/cards/views.py
    - backend/src/baserow/contrib/pipe/api/cards/serializers.py
    - backend/src/baserow/contrib/pipe/api/cards/errors.py
    - backend/src/baserow/contrib/pipe/api/phases/serializers.py
    - backend/src/baserow/contrib/pipe/api/phases/views.py
decisions:
  - PhaseRuleViolationError handled via manual try/except in CardMoveView (not @map_exceptions) to return structured failed_rules JSON body — map_exceptions only supports string details via .format(e=exc)
  - Phase serializer contradiction check uses serializer context injection (context={'phase': phase}) — PhaseView.patch() now instantiates UpdatePhaseSerializer directly instead of using @validate_body decorator
  - field_visibility keys are always str(field_id) — JSON object keys are always strings, int() cast needed when querying RequiredFieldRule.field_id
metrics:
  duration_minutes: 2
  completed_date: "2026-02-26"
  tasks_completed: 2
  files_created: 0
  files_modified: 6
---

# Phase 04 Plan 02: Rule Enforcement and Field Visibility Wiring Summary

**One-liner:** Rule validation wired into card transitions with skip-phase enforcement and phase-controlled field visibility in card detail responses.

## What Was Built

### Task 1: Rule Validation in CardService.transition_card()

**service.py** — Modified `CardService.transition_card()` to call `PhaseRuleHandler.validate_exit_rules()` inside the `select_for_update` locked transaction:

- `_get_intermediate_phases(from_phase, to_phase)` — private classmethod that returns all phases strictly between `from_phase` and `to_phase` (exclusive) ordered by ascending `order`. Returns empty list for backward moves.
- `is_forward = to_phase.order > from_phase.order` — direction computed after acquiring the lock.
- Skip-phase enforcement: loops through intermediate phases and calls `validate_exit_rules()` for each before validating the source phase.
- Source phase exit rules validated last (still inside the lock — Pitfall 1 avoided).
- Import of `PhaseRuleHandler` from `baserow.contrib.pipe.handler` added.

**api/cards/errors.py** — Added `ERROR_PHASE_RULE_VIOLATION` constant (HTTP 400, structured message).

**api/cards/views.py** — `CardMoveView.post()` handles `PhaseRuleViolationError` via explicit try/except:
- Returns `{"error": "ERROR_PHASE_RULE_VIOLATION", "detail": "...", "failed_rules": [...]}` with HTTP 400.
- `failed_rules` array carries `{field_id, field_name, message, rule_type}` per failed rule.
- This allows the frontend to render a validation modal with the checklist of missing fields.

### Task 2: Field Visibility PATCH Endpoint and Card Detail Filtering

**api/phases/serializers.py** — Extended `UpdatePhaseSerializer`:
- `field_visibility` DictField with `child=BooleanField()` — already existed, now has `help_text`.
- Added `validate()` method: when `field_visibility` contains hidden entries (`False`), queries for active `RequiredFieldRule` records on those field IDs. Raises `ValidationError` listing conflicting field IDs if any are found. Phase instance injected via `context={'phase': phase}`.

**api/phases/views.py** — `PhaseView.patch()` updated:
- Removed `@validate_body(UpdatePhaseSerializer)` decorator.
- Now instantiates `UpdatePhaseSerializer(data=request.data, context={'phase': phase})` directly so the contradiction guard can access the phase instance.

**api/cards/serializers.py** — Added `CardSerializer.to_representation()`:
- Gets `instance.current_phase.field_visibility`.
- Filters `data["data"]` dict: keeps keys absent from visibility map (default visible) or explicitly `True`.
- Skips filtering when `vis_config` is empty (all fields visible by default).
- System fields (`id`, `card_number`, `current_phase_id`, etc.) are never filtered.

## Verification Results

All 6 verification criteria met:

1. `validate_exit_rules()` called at lines 78 and 81, after `select_for_update` at line 63 — inside the lock.
2. Skip-phase enforcement: `_get_intermediate_phases()` queries `order__gt/order__lt` and loops before source phase validation.
3. `PhaseRuleViolationError` mapped to HTTP 400 with `failed_rules` structured payload.
4. Phase PATCH with `field_visibility: {"42": false}` passes through `UpdatePhaseSerializer.validate()` → `PhaseHandler.update_phase()` → `phase.field_visibility = {"42": false}`.
5. Attempting to hide a field with active required rule triggers `ValidationError` listing conflicting IDs.
6. `CardSerializer.to_representation()` removes hidden fields from `data` dict.

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | a717e9c62 | feat(04-02): wire PhaseRuleHandler into CardService.transition_card() with skip-phase enforcement |
| 2 | 0716d4f4c | feat(04-02): add field_visibility contradiction validation and CardSerializer phase filtering |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] PhaseRuleViolationError cannot use @map_exceptions for structured JSON detail**
- **Found during:** Task 1
- **Issue:** `map_exceptions` detail formatting uses `value[2].format(e=exc)` — expects a string, not a dict. The plan's `lambda e: {"failed_rules": e.failed_rules}` would cause an `AttributeError` at `.format()` call time.
- **Fix:** Replaced `@map_exceptions` mapping with explicit `try/except PhaseRuleViolationError` in `CardMoveView.post()` returning a `Response` with the full structured body including `failed_rules`.
- **Files modified:** `backend/src/baserow/contrib/pipe/api/cards/views.py`
- **Commit:** a717e9c62

**2. [Rule 2 - Missing critical functionality] Phase context not available in UpdatePhaseSerializer via @validate_body**
- **Found during:** Task 2
- **Issue:** `@validate_body(UpdatePhaseSerializer)` passes only the body data, not the phase instance. The `validate()` contradiction check requires the phase instance to query `RequiredFieldRule`.
- **Fix:** Removed `@validate_body` decorator from `PhaseView.patch()`. Now instantiates serializer manually with `context={'phase': phase}`.
- **Files modified:** `backend/src/baserow/contrib/pipe/api/phases/views.py`
- **Commit:** 0716d4f4c

## Self-Check: PASSED
