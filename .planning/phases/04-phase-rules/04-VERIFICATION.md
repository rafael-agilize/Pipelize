---
phase: 04-phase-rules
verified: 2026-02-26T00:00:00Z
status: passed
score: 14/14 must-haves verified
re_verification: false
---

# Phase 04: Phase Rules Verification Report

**Phase Goal:** Phase rules and field visibility — polymorphic rule engine, exit validation on card transitions, field visibility config
**Verified:** 2026-02-26
**Status:** passed
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| #  | Truth                                                                                       | Status     | Evidence                                                                                                              |
|----|---------------------------------------------------------------------------------------------|------------|-----------------------------------------------------------------------------------------------------------------------|
| 1  | Admin can create a RequiredFieldRule on a phase via API with field_id and direction         | VERIFIED   | `PhaseRuleListView.post()` → `PhaseRuleHandler.create_rule()` → `RequiredFieldRule.objects.create()` wired end-to-end |
| 2  | Admin can list all active rules for a phase                                                 | VERIFIED   | `PhaseRuleListView.get()` calls `PhaseRuleHandler.get_active_rules_for_phase()` with `is_active=True` filter          |
| 3  | Admin can update a rule (toggle is_active, change direction)                                | VERIFIED   | `PhaseRuleView.patch()` → `PhaseRuleHandler.update_rule()` with allowed_fields enforcement                            |
| 4  | Admin can delete a rule                                                                     | VERIFIED   | `PhaseRuleView.delete()` → `PhaseRuleHandler.delete_rule()` returns HTTP 204                                          |
| 5  | `PhaseRuleHandler.validate_exit_rules()` raises `PhaseRuleViolationError` on empty fields  | VERIFIED   | `handler.py` lines 458–486: iterates active rules, calls `rule_type.validate_exit()`, appends `get_error_payload()`  |
| 6  | Error payload includes field_id, field_name, and human-readable message per failed rule     | VERIFIED   | `RequiredFieldRuleType.get_error_payload()` returns `{field_id, field_name, message, rule_type}`                      |
| 7  | Card move with missing required fields returns HTTP 400 with structured validation errors   | VERIFIED   | `CardMoveView.post()` explicit `try/except PhaseRuleViolationError` returns `{"error": ..., "failed_rules": [...]}`   |
| 8  | Rules with direction=forward do NOT block backward transitions                              | VERIFIED   | `validate_exit_rules()` skips rules where `rule.direction == DIRECTION_FORWARD and not is_forward`                    |
| 9  | Rules with direction=any block transitions in both directions                               | VERIFIED   | Same logic: direction=any never skipped regardless of `is_forward` value                                              |
| 10 | Skip-phase enforcement: moving from Phase 1 to Phase 3 validates exit rules on Phase 2     | VERIFIED   | `CardService._get_intermediate_phases()` queries `order__gt / order__lt`, looped before source phase in `transition_card()` |
| 11 | Admin can PATCH a phase to set field_visibility config                                      | VERIFIED   | `PhaseView.patch()` instantiates `UpdatePhaseSerializer(data=..., context={"phase": phase})` → `PhaseHandler.update_phase(field_visibility=...)` |
| 12 | Card detail API hides fields marked invisible in field_visibility                           | VERIFIED   | `CardSerializer.to_representation()` filters `data["data"]` using `vis_config.get(k, True)` — absent = visible       |
| 13 | A hidden field cannot be required — API guards against this contradiction                   | VERIFIED   | `UpdatePhaseSerializer.validate()` queries `RequiredFieldRule.objects.filter(phase=phase, is_active=True, field_id__in=hidden_ids)` and raises `ValidationError` |
| 14 | validate_exit_rules() is called inside the select_for_update locked transaction             | VERIFIED   | `service.py` lock at line 63, `validate_exit_rules()` at lines 78 and 81 — after lock, before `card.save()`          |

**Score:** 14/14 truths verified

---

## Required Artifacts

### Plan 04-01 Artifacts

| Artifact                                                                    | Provides                                                       | Status     | Details                                                                                       |
|-----------------------------------------------------------------------------|----------------------------------------------------------------|------------|-----------------------------------------------------------------------------------------------|
| `backend/src/baserow/contrib/pipe/models.py`                                | `PhaseRule` base model + `RequiredFieldRule` concrete subtype  | VERIFIED   | Lines 223–288: correct mixin stack (`CreatedAndUpdatedOnMixin + PolymorphicContentTypeMixin + models.Model + WithRegistry`), `db_table="pipe_phase_rule"` and `db_table="pipe_required_field_rule"` |
| `backend/src/baserow/contrib/pipe/registries.py`                            | `PhaseRuleType` abstract base + `phase_rule_type_registry`     | VERIFIED   | 54-line file: `PhaseRuleType` with abstract `validate_exit()` and `get_error_payload()`, `PhaseRuleTypeRegistry`, singleton `phase_rule_type_registry = PhaseRuleTypeRegistry()` |
| `backend/src/baserow/contrib/pipe/rule_types.py`                            | `RequiredFieldRuleType` with validate_exit() and get_error_payload() | VERIFIED | `type = "required_field"`, `model_class` as `@property` (avoids circular import), validates `card.data.get(str(rule.field_id))` for None/empty |
| `backend/src/baserow/contrib/pipe/handler.py`                               | `PhaseRuleHandler` with full CRUD and `validate_exit_rules()`  | VERIFIED   | Lines 421–594: `get_active_rules_for_phase()`, `validate_exit_rules()`, `validate_entry_rules()`, `get_rule()`, `create_rule()`, `update_rule()`, `delete_rule()` — all substantive |
| `backend/src/baserow/contrib/pipe/api/phase_rules/views.py`                 | `PhaseRuleListView` and `PhaseRuleView` for CRUD               | VERIFIED   | 233-line file: GET/POST on list view, GET/PATCH/DELETE on detail view with permissions, `@map_exceptions`, `@validate_body` |

### Plan 04-02 Artifacts

| Artifact                                                                    | Provides                                                       | Status     | Details                                                                                       |
|-----------------------------------------------------------------------------|----------------------------------------------------------------|------------|-----------------------------------------------------------------------------------------------|
| `backend/src/baserow/contrib/pipe/service.py`                               | `CardService.transition_card()` with rule validation inside locked transaction | VERIFIED | `validate_exit_rules()` at lines 78 and 81, after `select_for_update` at line 63, before `card.save()` at line 85 |
| `backend/src/baserow/contrib/pipe/api/cards/views.py`                       | `CardMoveView` with explicit `PhaseRuleViolationError` handling | VERIFIED   | Lines 375–389: explicit `try/except PhaseRuleViolationError` returning `{"error": ..., "detail": ..., "failed_rules": e.failed_rules}` with HTTP 400 |
| `backend/src/baserow/contrib/pipe/api/cards/serializers.py`                 | `CardSerializer` filtering data by phase field_visibility      | VERIFIED   | `to_representation()` at lines 78–105: filters `data["data"]` dict using `vis_config.get(k, True)` |
| `backend/src/baserow/contrib/pipe/api/phases/serializers.py`                | `UpdatePhaseSerializer` with `field_visibility` DictField      | VERIFIED   | Lines 43–103: `DictField(child=BooleanField())` with `validate()` contradiction guard querying `RequiredFieldRule` |

---

## Key Link Verification

### Plan 04-01 Key Links

| From                          | To                            | Via                                                       | Status  | Details                                                                                                 |
|-------------------------------|-------------------------------|-----------------------------------------------------------|---------|---------------------------------------------------------------------------------------------------------|
| `handler.py`                  | `models.py`                   | `specific_iterator` on `PhaseRule` queryset               | WIRED   | `from baserow.core.db import specific_iterator` at line 431; `specific_iterator(qs)` called at line 436 |
| `registries.py`               | `rule_types.py`               | `phase_rule_type_registry.register(RequiredFieldRuleType())` | WIRED | `apps.py` lines 105–108: `from ... import phase_rule_type_registry, RequiredFieldRuleType; phase_rule_type_registry.register(RequiredFieldRuleType())` |
| `api/phase_rules/views.py`    | `handler.py`                  | `PhaseRuleHandler.` method calls                          | WIRED   | Lines 64, 101, 143, 193, 231 in views.py all call `PhaseRuleHandler` methods                            |

### Plan 04-02 Key Links

| From                          | To                            | Via                                                       | Status  | Details                                                                                                 |
|-------------------------------|-------------------------------|-----------------------------------------------------------|---------|---------------------------------------------------------------------------------------------------------|
| `service.py`                  | `handler.py`                  | `PhaseRuleHandler.validate_exit_rules()` inside `select_for_update` | WIRED | `from baserow.contrib.pipe.handler import PhaseRuleHandler` at line 6; called at lines 78 and 81 inside `transaction.atomic()` block |
| `api/cards/views.py`          | `exceptions.py`               | `PhaseRuleViolationError` explicit try/except             | WIRED   | `from ... import PhaseRuleViolationError` at line 15; `except PhaseRuleViolationError as e` at line 379  |
| `api/cards/serializers.py`    | `models.py`                   | `instance.current_phase.field_visibility` for field filtering | WIRED | `phase = getattr(instance, "current_phase", None)` at line 94; `vis_config = phase.field_visibility or {}` at line 96 |

---

## Requirements Coverage

| Requirement | Source Plan | Description                                                              | Status    | Evidence                                                                 |
|-------------|-------------|--------------------------------------------------------------------------|-----------|--------------------------------------------------------------------------|
| RULE-01     | 04-01       | Admin can define required fields per phase before card progression       | SATISFIED | `RequiredFieldRule` model + `PhaseRuleHandler.create_rule()` + CRUD API verified end-to-end |
| RULE-02     | 04-02       | System blocks card movement to next phase if required fields are empty   | SATISFIED | `CardService.transition_card()` calls `validate_exit_rules()` inside lock; `CardMoveView` returns HTTP 400 with structured payload |
| RULE-03     | 04-01       | User sees clear validation errors when attempting blocked transitions    | SATISFIED | `failed_rules` array in HTTP 400 response carries `{field_id, field_name, message, rule_type}` per failed rule |
| RULE-04     | 04-02       | Admin can configure conditional field visibility based on current phase  | SATISFIED | `Phase.field_visibility` JSONField + `UpdatePhaseSerializer` PATCH endpoint + `CardSerializer.to_representation()` filtering |

All 4 requirement IDs from PLAN frontmatter accounted for. REQUIREMENTS.md maps all RULE-01 through RULE-04 to Phase 4 — none orphaned.

---

## Anti-Patterns Found

No anti-patterns found in phase 04 files. The single `return []` in `service.py` line 28 is the legitimate early-return for backward moves in `_get_intermediate_phases()`, not a stub. `validate_entry_rules()` in `handler.py` is a documented `pass` with explicit comment "Future extensibility" — acceptable as intentional no-op.

---

## Human Verification Required

### 1. Direction enforcement — backward move UI

**Test:** Create a card in Phase 2 with an empty required field governed by a `direction=forward` rule. Attempt to move the card backward to Phase 1.
**Expected:** The move succeeds without any validation error — the forward-only rule should not fire.
**Why human:** UI behavior and end-to-end state flow cannot be fully traced from static analysis alone.

### 2. Field visibility — hidden fields not in card detail response

**Test:** Set `field_visibility: {"42": false}` on a phase via PATCH. Retrieve a card currently in that phase. Verify field `"42"` is absent from the `data` dict in the response.
**Expected:** Field key `"42"` does not appear in `data`. Other fields remain visible.
**Why human:** Requires a live API call against actual database state.

### 3. Contradiction guard — UI feedback

**Test:** In the phase settings panel, toggle a field to "not visible" while a required rule for that field is active.
**Expected:** The API returns HTTP 400 with a `field_visibility` validation error listing the conflicting field IDs.
**Why human:** UI rendering of the error response requires a real browser session.

---

## Deviations from Plan (Accepted)

Both deviations were caught and fixed by the executor during implementation:

1. **PhaseRuleViolationError cannot use `@map_exceptions` for structured JSON** — `map_exceptions` calls `.format(e=exc)` expecting a string, not a dict. Fixed by using explicit `try/except` in `CardMoveView.post()` returning the full structured body. Result is functionally equivalent and actually cleaner.

2. **Phase context unavailable in `UpdatePhaseSerializer` via `@validate_body`** — The decorator passes only body data, not the phase instance needed for the contradiction guard. Fixed by removing `@validate_body` from `PhaseView.patch()` and instantiating the serializer with `context={"phase": phase}`. Correct approach per Baserow serializer context patterns.

---

## Commit Verification

All 4 commits confirmed present in git history:

| Commit      | Plan  | Description                                                              |
|-------------|-------|--------------------------------------------------------------------------|
| `68a2839f1` | 04-01 | feat(04-01): add PhaseRule model, registry, RequiredFieldRuleType, PhaseRuleHandler |
| `640c2e035` | 04-01 | feat(04-01): add Phase Rule CRUD REST API with polymorphic serialization |
| `a717e9c62` | 04-02 | feat(04-02): wire PhaseRuleHandler into CardService.transition_card() with skip-phase enforcement |
| `0716d4f4c` | 04-02 | feat(04-02): add field_visibility contradiction validation and CardSerializer phase filtering |

---

_Verified: 2026-02-26_
_Verifier: Claude (gsd-verifier)_
