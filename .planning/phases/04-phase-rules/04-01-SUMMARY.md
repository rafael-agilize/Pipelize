---
phase: 04-phase-rules
plan: "01"
subsystem: phase-rules
tags: [polymorphic-model, registry-pattern, phase-rules, crud-api, validation]
dependency_graph:
  requires:
    - 02-01 (Phase model)
    - 02-02 (Card model)
  provides:
    - PhaseRule polymorphic model
    - phase_rule_type_registry singleton
    - RequiredFieldRuleType
    - PhaseRuleHandler.validate_exit_rules()
    - Phase Rule CRUD REST API
  affects:
    - 04-02 (CardService.transition_card() wires validate_exit_rules)
tech_stack:
  added: []
  patterns:
    - PolymorphicContentTypeMixin + WithRegistry (mirrors FieldRule)
    - ModelRegistryMixin + CustomFieldsRegistryMixin + Registry for phase_rule_type_registry
    - specific_iterator for queryset-to-concrete-subtype resolution
key_files:
  created:
    - backend/src/baserow/contrib/pipe/registries.py
    - backend/src/baserow/contrib/pipe/rule_types.py
    - backend/src/baserow/contrib/pipe/migrations/0010_phase_rule.py
    - backend/src/baserow/contrib/pipe/api/phase_rules/__init__.py
    - backend/src/baserow/contrib/pipe/api/phase_rules/errors.py
    - backend/src/baserow/contrib/pipe/api/phase_rules/serializers.py
    - backend/src/baserow/contrib/pipe/api/phase_rules/views.py
  modified:
    - backend/src/baserow/contrib/pipe/models.py
    - backend/src/baserow/contrib/pipe/handler.py
    - backend/src/baserow/contrib/pipe/exceptions.py
    - backend/src/baserow/contrib/pipe/signals.py
    - backend/src/baserow/contrib/pipe/apps.py
    - backend/src/baserow/contrib/pipe/api/urls.py
decisions:
  - PhaseRuleType uses @property for model_class in RequiredFieldRuleType to avoid circular import at module level
  - Permission model for rule writes reuses UpdatePhaseOperationType (pipe admin gate) per Baserow convention
  - RequiredFieldRule.field_id is PositiveIntegerField (not FK) — avoids cascade complexity, matches ConnectorField pattern
  - migration 0010 numbered after 0009 (rename indexes) — written manually per project convention
metrics:
  duration_minutes: 4
  completed_date: "2026-02-26"
  tasks_completed: 2
  files_created: 7
  files_modified: 6
---

# Phase 04 Plan 01: PhaseRule Model, Registry, and CRUD API Summary

**One-liner:** Polymorphic PhaseRule model with RequiredFieldRuleType registry, PhaseRuleHandler validation, and CRUD REST API.

## What Was Built

### Task 1: Backend Infrastructure

**PhaseRule model** (`models.py`): Polymorphic base model using the `FieldRule` mixin stack (`CreatedAndUpdatedOnMixin + PolymorphicContentTypeMixin + models.Model + WithRegistry`). FK to `pipe.Phase`, `is_active` boolean, `content_type` FK for polymorphism.

**RequiredFieldRule model** (`models.py`): Concrete subtype with `field_id` (PositiveIntegerField, not FK) and `direction` (`forward`/`any`). DB tables: `pipe_phase_rule` and `pipe_required_field_rule`.

**registries.py**: `PhaseRuleType` abstract base (with abstract `validate_exit()` and `get_error_payload()` methods), `PhaseRuleTypeRegistry`, and `phase_rule_type_registry` singleton.

**rule_types.py**: `RequiredFieldRuleType` — validates `card.data.get(str(rule.field_id))` is non-empty. `get_error_payload()` returns `{field_id, field_name, message, rule_type}`. `_get_field_name()` uses Field query with DoesNotExist fallback.

**PhaseRuleHandler** (`handler.py`):
- `get_active_rules_for_phase()` — filters active rules, resolves via `specific_iterator`
- `validate_exit_rules()` — respects direction config and field visibility safety net, raises `PhaseRuleViolationError` with structured `failed_rules` list
- `validate_entry_rules()` — pass (reserved for future rule types)
- `create_rule()`, `update_rule()`, `delete_rule()` — atomic with signal dispatch

**Exceptions**: `PhaseRuleViolationError(failed_rules: list)` and `PhaseRuleNotFoundError`.

**Signals**: `phase_rule_created`, `phase_rule_updated`, `phase_rule_deleted`.

**Migration 0010**: Creates `pipe_phase_rule` and `pipe_required_field_rule` tables.

### Task 2: CRUD REST API

**api/phase_rules/**: New package with views, serializers, errors.

Endpoints:
- `GET /api/pipe/phases/{phase_id}/rules/` — list active rules (polymorphic response)
- `POST /api/pipe/phases/{phase_id}/rules/` — create rule (requires UpdatePhase permission)
- `GET /api/pipe/phases/{phase_id}/rules/{rule_id}/` — get single rule
- `PATCH /api/pipe/phases/{phase_id}/rules/{rule_id}/` — update rule (toggle is_active, change direction/field_id)
- `DELETE /api/pipe/phases/{phase_id}/rules/{rule_id}/` — delete rule (204)

Serializers: `BasePhaseRuleSerializer`, `RequiredFieldRuleSerializer`, `CreatePhaseRuleSerializer`, `UpdatePhaseRuleSerializer`, `serialize_phase_rule()` / `serialize_phase_rules()` helper functions.

## Verification Results

All 5 verification points passed:
1. `PhaseRule` and `RequiredFieldRule` models import without errors
2. `phase_rule_type_registry.get("required_field")` returns `RequiredFieldRuleType`
3. `PhaseRuleHandler.validate_exit_rules()` raises `PhaseRuleViolationError` with structured `failed_rules` (keys: field_id, field_name, message, rule_type)
4. API views import without errors
5. Migration file `0010_phase_rule.py` exists

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | 68a2839f1 | feat(04-01): add PhaseRule model, registry, RequiredFieldRuleType, PhaseRuleHandler |
| 2 | 640c2e035 | feat(04-01): add Phase Rule CRUD REST API with polymorphic serialization |

## Deviations from Plan

None - plan executed exactly as written.

## Self-Check: PASSED
