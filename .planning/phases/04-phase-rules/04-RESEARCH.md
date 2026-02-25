# Phase 4: Phase Rules - Research

**Researched:** 2026-02-25
**Domain:** Django polymorphic rule models, transition validation hooks, conditional visibility REST API
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Rule Configuration UX
- Phase settings panel: gear icon on each phase opens a side panel where admin toggles fields as required
- Toggle switches per field — list all pipe fields with on/off toggles for "Required" and "Visible"
- Subtle badge/icon (shield or lock) on the phase header when rules are configured
- Only user-editable fields can be marked as required — auto-generated and read-only fields excluded
- Only pipe admins can configure phase rules
- No rule copying between phases — each phase configured independently
- No preview or explanation in the settings panel — toggles are self-explanatory
- Existing cards are not retroactively flagged — rules enforced only on next move attempt

#### Validation Feedback
- Modal with checklist pops up when a card transition is blocked
- Modal shows the missing required fields with inline input widgets — user can fill them right there
- Auto-move: once all required fields are filled in the modal, the card moves automatically without a second confirmation
- API error response includes structured data: field IDs, field names, and human-readable messages so the frontend can highlight specific fields

#### Conditional Field Visibility
- Fields configured as "not visible" in a phase are hidden entirely from the card detail view
- Configured in the same settings panel as required fields — "Visible" toggle alongside "Required" toggle per field
- All fields are visible by default — admin explicitly hides fields
- A hidden field cannot be marked as required — the "Required" toggle is disabled/grayed out when "Visible" is off (prevents contradictions)

#### Rule Enforcement Scope
- Direction is configurable per phase: admin can choose whether exit rules apply to forward-only or any direction
- Same enforcement everywhere — rules are validated at the API level, so kanban drag-drop, API calls, and any other trigger hit the same validation
- No admin overrides — rules are absolute; if fields are missing, the card cannot move
- Cards must pass through each phase's exit rules — no skipping phases (moving from Phase 1 to Phase 3 requires satisfying Phase 1 and Phase 2 exit rules)

### Claude's Discretion
- Exact layout and styling of the phase settings panel
- Icon choice for the phase rules indicator
- Animation/transition behavior for the validation modal
- How inline field widgets render in the modal vs card detail

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| RULE-01 | Admin can define required fields per phase that must be filled before card progression | `PhaseRule` model with `PolymorphicContentTypeMixin` + `phase_rule_type_registry`; `RequiredFieldRuleType` stores `field_id` + `direction` config on the Phase |
| RULE-02 | System blocks card movement to next phase if required fields are empty | `PhaseRuleHandler.validate_exit_rules(card, from_phase)` called inside `CardService.transition_card()` before the `card.save()`; raises `PhaseRuleViolationError` with structured payload; the existing `select_for_update` transaction on the Card row already wraps this call |
| RULE-03 | User sees clear validation errors when attempting blocked transitions | `PhaseRuleViolationError` carries `failed_rules: list[dict]` with `field_id`, `field_name`, `message`; API maps this exception to HTTP 400 with JSON body; frontend parses structured payload to render the modal checklist |
| RULE-04 | Admin can configure conditional field visibility based on current phase | `Phase.field_visibility` JSONField already established in Phase 2 `02-01-PLAN.md`; this phase adds the REST endpoint to read/write it and the card detail serializer to filter fields by current phase visibility config |
</phase_requirements>

---

## Summary

Phase 4 adds two distinct capabilities on top of the Phase 2 core models: (1) enforced exit rules that block card transitions when required fields are empty, and (2) a REST API for the conditional field visibility configuration that was already stored but never exposed.

For exit rules, the closest Baserow analogy is the existing `FieldRule` / `FieldRuleType` / `FieldRuleHandler` system in `baserow.contrib.database.field_rules`. That system uses `PolymorphicContentTypeMixin` + `WithRegistry` on the base model, a `ModelRegistryMixin` registry, and a handler class that iterates registered rule types. Phase 4 mirrors that pattern exactly: a `PhaseRule` model attached to a `Phase` (not a `Table`), a `phase_rule_type_registry`, an initial `RequiredFieldRuleType` concrete subclass, and a `PhaseRuleHandler` whose `validate_exit_rules(card, from_phase)` is called from inside the already-locked `CardService.transition_card()` transaction. This is zero new infrastructure — it reuses proven Baserow patterns end-to-end.

For field visibility, the `Phase.field_visibility` JSONField was already designed and migration-ready in Phase 2. This phase adds the REST API that exposes it (a simple PATCH on the phase resource is sufficient), and ensures the card detail serializer strips hidden fields from the response when the card's current phase has visibility rules. The frontend settings panel and the card detail view both consume the same `field_visibility` dict.

**Primary recommendation:** Model `PhaseRule` exactly after `FieldRule` (same mixin stack: `PolymorphicContentTypeMixin + WithRegistry + CreatedAndUpdatedOnMixin`). Wire `PhaseRuleHandler.validate_exit_rules()` into `CardService.transition_card()` before `card.save()`. Expose `Phase.field_visibility` through a dedicated PATCH endpoint and filter card detail fields on read.

---

## Standard Stack

### Core (Verified from codebase)

| Component | Location | Purpose | Why Standard |
|-----------|----------|---------|--------------|
| `PolymorphicContentTypeMixin` | `baserow.core.mixins` | Base mixin for `PhaseRule` model — provides `specific`, `specific_class`, `content_type` polymorphism | Identical pattern to `FieldRule`, `AutomationNode`, `Widget`, `Service` |
| `WithRegistry` | `baserow.core.mixins` | Adds `get_type()` and `get_type_registry()` contract to `PhaseRule` model | Required for registry-lookup shortcut on model instances |
| `CreatedAndUpdatedOnMixin` | `baserow.core.mixins` | `created_on` / `updated_on` auto timestamps | Standard across all entity models |
| `ModelInstanceMixin` | `baserow.core.registry` | Required on `PhaseRuleType` subclass — links type to model class | Same pattern as `FieldRuleType` |
| `CustomFieldsInstanceMixin` | `baserow.core.registry` | Enables per-type serializer field extension via `allowed_fields` / `serializer_field_names` | Required for polymorphic REST serialization |
| `ModelRegistryMixin` | `baserow.core.registry` | Adds `get_by_model()` to the registry | Required for `specific_iterator` to resolve types |
| `CustomFieldsRegistryMixin` | `baserow.core.registry` | Enables registry to build per-type serializers | Required for `BasePolymorphicSerializer` integration |
| `Registry` | `baserow.core.registry` | Base registry class with `register()`, `get()` | Standard entry point |
| `specific_iterator` | `baserow.core.db` | Resolves `FieldRule`-style queryset to concrete subtypes with minimum queries | Used in `PhaseRuleHandler.applicable_rules()` |
| `BasePolymorphicSerializer` | `baserow.api.polymorphic` | DRF serializer that reads `type` field and delegates to per-type serializer | Used for PhaseRule REST API read/write |
| `ContentType` | `django.contrib.contenttypes.models` | Stores the concrete subtype of each `PhaseRule` row | Auto-populated by `PolymorphicContentTypeMixin.save()` |
| `transaction.atomic()` | `django.db.transaction` | All mutations are wrapped atomically | Standard for all handler methods |
| `select_for_update(of=("self",))` | Django ORM | Already on Card row in `CardService.transition_card()` — validation hook runs inside this lock | No new lock needed |

### Supporting

| Library | Purpose | When to Use |
|---------|---------|-------------|
| `drf_spectacular` `@extend_schema` | OpenAPI annotation for PhaseRule CRUD endpoints | All new API views |
| `@map_exceptions` | Maps `PhaseRuleViolationError` → HTTP 400 in API layer | `CardMoveView.post()` exception decorator |
| DRF `serializers.ValidationError` | Used inside `PhaseRuleHandler` if preferred over custom exception | Alternative to custom exception; `map_exceptions` approach is more Baserow-idiomatic |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `PolymorphicContentTypeMixin` + registry | Plain JSONField on Phase for rule config | JSONField is simpler now but forecloses future rule types (conditional rules, regex rules, etc.) — the plan already specifies the polymorphic approach |
| Separate `RequiredFieldRule` concrete model | Single non-polymorphic `PhaseRule` with `rule_type` CharField | Non-polymorphic is simpler but contradicts the plan's `phase_rule_type_registry` decision and loses future extensibility |
| Dedicated `field_visibility` endpoint | Reusing Phase PATCH endpoint | Same thing — Phase PATCH already exists from Phase 2; adding `field_visibility` to its `UpdatePhaseSerializer` is cleanest |

---

## Architecture Patterns

### Recommended Module Structure (within `contrib/pipe/`)

```
contrib/pipe/
├── models.py                         # Add PhaseRule (base), RequiredFieldRule (concrete)
├── handler.py                        # Add PhaseRuleHandler class
├── service.py                        # Modify CardService.transition_card() to call PhaseRuleHandler
├── exceptions.py                     # Add PhaseRuleViolationError, PhaseRuleNotFoundError
├── signals.py                        # Add phase_rule_created, phase_rule_updated, phase_rule_deleted
├── registries.py                     # New file: phase_rule_type_registry
├── rule_types.py                     # New file: RequiredFieldRuleType (concrete PhaseRuleType)
├── apps.py                           # Register phase_rule_type_registry + RequiredFieldRuleType
├── api/
│   ├── phase_rules/
│   │   ├── __init__.py
│   │   ├── views.py                  # PhaseRuleListView, PhaseRuleView
│   │   └── serializers.py            # BasePhaseRuleSerializer, PhaseRulePolymorphicSerializer
│   ├── phases/
│   │   └── serializers.py            # Extend UpdatePhaseSerializer with field_visibility
│   └── urls.py                       # Add phase rule endpoints
└── migrations/
    └── NNNN_phase_rule.py            # PhaseRule base + RequiredFieldRule tables
```

### Pattern 1: PhaseRule Model (mirrors FieldRule exactly)

**What:** A polymorphic base model attached to `Phase`. Each concrete subtype (e.g., `RequiredFieldRule`) subclasses this via Django model inheritance (one-to-one pointer). `PolymorphicContentTypeMixin` provides `specific` / `specific_class` lazy properties that resolve to the concrete subtype instance.

**Source:** `baserow/contrib/database/field_rules/models.py` (verified)

```python
from functools import cached_property
from django.contrib.contenttypes.models import ContentType
from django.db import models
from baserow.core.mixins import CreatedAndUpdatedOnMixin, PolymorphicContentTypeMixin, WithRegistry

class PhaseRule(
    CreatedAndUpdatedOnMixin,
    PolymorphicContentTypeMixin,
    models.Model,
    WithRegistry,
):
    phase = models.ForeignKey(
        "pipe.Phase",
        null=False,
        on_delete=models.CASCADE,
        related_name="rules",
    )
    is_active = models.BooleanField(default=True)
    content_type = models.ForeignKey(
        ContentType,
        verbose_name="content type",
        related_name="phase_rule",
        on_delete=models.CASCADE,
    )

    @cached_property
    def type(self):
        return self.get_type().type

    @staticmethod
    def get_type_registry():
        from baserow.contrib.pipe.registries import phase_rule_type_registry
        return phase_rule_type_registry
```

### Pattern 2: RequiredFieldRule Concrete Subtype

**What:** A concrete subtype of `PhaseRule` that stores `field_id` (the pipe field that must be non-empty) and `direction` (which direction of transition triggers the rule).

```python
class RequiredFieldRule(PhaseRule):
    """
    A phase rule that requires a specific field to be non-empty
    before a card can exit this phase.
    """
    DIRECTION_FORWARD = "forward"
    DIRECTION_ANY = "any"
    DIRECTION_CHOICES = [
        (DIRECTION_FORWARD, "Forward only"),
        (DIRECTION_ANY, "Any direction"),
    ]

    # The pipe field (by integer ID, matching the key in Card.data JSONField)
    field_id = models.PositiveIntegerField(
        help_text="The pipe field ID that must be non-empty before exit."
    )
    direction = models.CharField(
        max_length=16,
        choices=DIRECTION_CHOICES,
        default=DIRECTION_FORWARD,
        help_text="Whether the rule applies to forward-only or any-direction transitions.",
    )

    class Meta:
        db_table = "pipe_required_field_rule"
```

### Pattern 3: PhaseRuleType Registry (mirrors FieldRulesTypeRegistry)

**Source:** `baserow/contrib/database/field_rules/registries.py` (verified)

```python
# registries.py
from baserow.core.registry import (
    CustomFieldsInstanceMixin,
    CustomFieldsRegistryMixin,
    Instance,
    ModelInstanceMixin,
    ModelRegistryMixin,
    Registry,
)

class PhaseRuleType(ModelInstanceMixin, CustomFieldsInstanceMixin, Instance):
    """Abstract base for all phase rule types."""
    model_class = PhaseRule

    allowed_fields = ["is_active", "type"]
    serializer_field_names = ["is_active", "type"]
    request_serializer_field_names = ["is_active", "type"]

    def validate_exit(self, card, rule) -> bool:
        """
        Return True if the card satisfies this rule for exit.
        Return False if the card is blocked.
        Subclasses must implement this.
        """
        raise NotImplementedError()

    def get_error_payload(self, card, rule) -> dict:
        """
        Return structured error payload when validate_exit returns False.
        Must include field_id, field_name, message.
        """
        raise NotImplementedError()

class PhaseRuleTypeRegistry(
    ModelRegistryMixin,
    CustomFieldsRegistryMixin,
    Registry,
):
    name = "phase_rule"

phase_rule_type_registry = PhaseRuleTypeRegistry()
```

### Pattern 4: RequiredFieldRuleType Implementation

```python
# rule_types.py
from baserow.contrib.pipe.registries import PhaseRuleType
from baserow.contrib.pipe.models import RequiredFieldRule

class RequiredFieldRuleType(PhaseRuleType):
    type = "required_field"
    model_class = RequiredFieldRule

    allowed_fields = ["is_active", "type", "field_id", "direction"]
    serializer_field_names = ["is_active", "type", "field_id", "direction"]
    request_serializer_field_names = ["is_active", "type", "field_id", "direction"]

    def validate_exit(self, card, rule) -> bool:
        """
        Check if the card's data dict has a non-empty value for rule.field_id.
        Empty = None, "", [], {}, 0 treated as missing based on field type semantics.
        """
        str_field_id = str(rule.field_id)
        value = card.data.get(str_field_id)
        if value is None or value == "" or value == [] or value == {}:
            return False
        return True

    def get_error_payload(self, card, rule) -> dict:
        return {
            "field_id": rule.field_id,
            "field_name": self._get_field_name(rule.field_id),
            "message": f"Field '{self._get_field_name(rule.field_id)}' is required before moving to the next phase.",
            "rule_type": self.type,
        }

    def _get_field_name(self, field_id: int) -> str:
        """Fetch the field's name from the database Field table."""
        from baserow.contrib.database.fields.models import Field
        try:
            return Field.objects.values_list("name", flat=True).get(pk=field_id)
        except Field.DoesNotExist:
            return f"field_{field_id}"
```

### Pattern 5: PhaseRuleHandler

**What:** Handler class that collects active rules for a phase, applies each rule type's `validate_exit()`, and raises `PhaseRuleViolationError` with a structured payload if any rule fails. Called from `CardService.transition_card()` inside the existing locked transaction.

```python
# handler.py (new class added alongside PhaseHandler and CardHandler)
from baserow.core.db import specific_iterator
from baserow.contrib.pipe.exceptions import PhaseRuleViolationError
from baserow.contrib.pipe.models import PhaseRule
from baserow.contrib.pipe.registries import phase_rule_type_registry

class PhaseRuleHandler:

    @classmethod
    def get_active_rules_for_phase(cls, phase):
        """
        Returns all active PhaseRule instances for the given phase,
        resolved to their concrete subtypes via specific_iterator.
        """
        qs = PhaseRule.objects.filter(phase=phase, is_active=True).select_related()
        return [rule.specific for rule in specific_iterator(qs)]

    @classmethod
    def validate_exit_rules(cls, card, from_phase):
        """
        Validate all active exit rules for `from_phase` against `card`.

        Raises PhaseRuleViolationError if any rule fails.
        Does nothing if all rules pass.

        Must be called inside CardService.transition_card() BEFORE card.save().
        """
        rules = cls.get_active_rules_for_phase(from_phase)
        failed = []
        for rule in rules:
            rule_type = phase_rule_type_registry.get_by_model(rule)
            if not rule_type.validate_exit(card, rule):
                failed.append(rule_type.get_error_payload(card, rule))

        if failed:
            raise PhaseRuleViolationError(failed_rules=failed)

    @classmethod
    def validate_entry_rules(cls, card, to_phase):
        """
        Validate all active entry rules for `to_phase` against `card`.
        Same logic as validate_exit_rules — future extensibility.
        """
        # Phase 4 only specifies exit rules; entry rules are a future extension.
        pass

    @classmethod
    def create_rule(cls, user, phase, rule_type_name, data) -> PhaseRule:
        from django.db import transaction
        from baserow.contrib.pipe.signals import phase_rule_created

        rule_type = phase_rule_type_registry.get(rule_type_name)
        with transaction.atomic():
            rule = rule_type.model_class.objects.create(
                phase=phase,
                is_active=data.get("is_active", True),
                field_id=data.get("field_id"),
                direction=data.get("direction", "forward"),
            )
            phase_rule_created.send(PhaseRuleHandler, rule=rule, user=user)
        return rule

    @classmethod
    def delete_rule(cls, user, rule):
        from django.db import transaction
        from baserow.contrib.pipe.signals import phase_rule_deleted

        with transaction.atomic():
            rule.delete()
            phase_rule_deleted.send(PhaseRuleHandler, rule=rule, user=user)
```

### Pattern 6: Hooking Validation into CardService.transition_card()

**What:** `CardService.transition_card()` from Phase 2 (plan 02-02) already uses `select_for_update(of=("self",))` inside `transaction.atomic()`. Phase 4 inserts the rule check after locking the card but before calling `card.save()`. No lock changes are needed — the existing Card lock is sufficient.

**Source:** Plan 02-02 `service.py` design (verified)

```python
# service.py — modified CardService.transition_card()
class CardService:
    @classmethod
    def transition_card(cls, user, card_id, to_phase):
        with transaction.atomic():
            card = Card.objects.select_for_update(of=("self",)).get(pk=card_id)
            from_phase = card.current_phase

            if from_phase.pk == to_phase.pk:
                raise CardAlreadyInPhaseError()

            # --- Phase 4: validate exit rules ---
            PhaseRuleHandler.validate_exit_rules(card, from_phase)

            # Validate skip-phase constraint: if moving forward, all intermediate
            # phases' exit rules must also pass.
            # (see Pattern 7 for skip-phase enforcement)

            card.current_phase = to_phase
            card.order = Decimal("0.5")
            card.save(update_fields=["current_phase", "order", "updated_on"])
            CardPhaseHistory.objects.create(
                card=card, user_id=user.pk, user_name=user.first_name,
                event_type="phase_changed",
                metadata={"from_phase_id": from_phase.pk, "to_phase_id": to_phase.pk}
            )
            card_phase_changed.send(CardService, card=card, user=user,
                                    from_phase=from_phase, to_phase=to_phase)
        return card
```

### Pattern 7: Skip-Phase Enforcement

**Locked decision:** "Cards must pass through each phase's exit rules — no skipping phases (moving from Phase 1 to Phase 3 requires satisfying Phase 1 and Phase 2 exit rules)."

Implementation approach: Before calling `validate_exit_rules(card, from_phase)`, compute the list of intermediate phases between `from_phase` and `to_phase` (by `order` field). For each intermediate phase, also call `validate_exit_rules(card, intermediate_phase)`. All must pass before the transition is allowed.

```python
@classmethod
def _get_intermediate_phases(cls, from_phase, to_phase):
    """
    Returns phases between from_phase and to_phase (exclusive of to_phase)
    ordered by .order field. Returns empty list if moving backward or same phase.
    """
    if from_phase.order >= to_phase.order:
        return []  # Backward or same — no intermediate phase validation needed
    return list(
        Phase.objects.filter(
            pipe=from_phase.pipe,
            order__gt=from_phase.order,
            order__lt=to_phase.order,
        ).order_by("order")
    )
```

### Pattern 8: PhaseRuleViolationError and API Exception Mapping

**What:** Custom exception carries structured payload. `@map_exceptions` decorator in `CardMoveView` maps it to HTTP 400 with a JSON body that includes the `failed_rules` list.

```python
# exceptions.py
class PhaseRuleViolationError(Exception):
    """Raised when a card cannot be moved because required fields are empty."""
    def __init__(self, failed_rules: list):
        self.failed_rules = failed_rules
        super().__init__(f"Phase rule violation: {len(failed_rules)} rule(s) failed")

class PhaseRuleNotFoundError(Exception):
    """Raised when a PhaseRule with the given ID does not exist."""

# api/cards/views.py — in CardMoveView
from baserow.contrib.pipe.exceptions import PhaseRuleViolationError

ERROR_PHASE_RULE_VIOLATION = "ERROR_PHASE_RULE_VIOLATION"

@extend_schema(...)
@map_exceptions({
    PhaseRuleViolationError: (
        HTTP_400_BAD_REQUEST,
        ERROR_PHASE_RULE_VIOLATION,
        lambda e: {"failed_rules": e.failed_rules},  # structured body
    ),
    ...
})
def post(self, request, card_id):
    ...
```

### Pattern 9: Conditional Field Visibility — Phase 2 Already Stores It

**What:** `Phase.field_visibility` is a `JSONField(default=dict)` already defined in the Phase 2 `02-01-PLAN.md` design. The dict maps `str(field_id)` → `bool` where `True` = visible, `False` = hidden. All fields are visible by default (absent key = visible).

This phase adds:
1. **PATCH endpoint extension**: The existing `UpdatePhaseSerializer` from Phase 2 needs `field_visibility` added as an optional field. The existing `PhaseView.patch()` endpoint already handles Phase updates — just extend the serializer.
2. **Card detail serializer filter**: When serving a card detail response, the serializer reads `card.current_phase.field_visibility` and strips hidden fields from the `data` dict before returning.

```python
# api/phases/serializers.py — extend UpdatePhaseSerializer
class UpdatePhaseSerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
    is_done_phase = serializers.BooleanField(required=False)
    field_visibility = serializers.DictField(
        child=serializers.BooleanField(),
        required=False,
        help_text="Map of field_id (str) to visibility bool. True=visible, False=hidden."
    )

# api/cards/serializers.py — CardSerializer filters data by phase visibility
class CardSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        visibility = instance.current_phase.field_visibility or {}
        # Filter: keep field if not in visibility map OR if visibility[field_id] is True
        filtered_data = {
            k: v for k, v in (data.get("data") or {}).items()
            if visibility.get(k, True)  # default visible
        }
        data["data"] = filtered_data
        return data
```

### Pattern 10: Phase Settings Panel REST API (Rule CRUD)

**What:** Two new API views for managing PhaseRules. Follows the same pattern as existing Phase views.

```
GET  /api/pipe/phases/{phase_id}/rules/         → list active rules
POST /api/pipe/phases/{phase_id}/rules/         → create a rule
GET  /api/pipe/phases/{phase_id}/rules/{rule_id}/ → get rule
PATCH /api/pipe/phases/{phase_id}/rules/{rule_id}/ → update rule (toggle is_active, change direction)
DELETE /api/pipe/phases/{phase_id}/rules/{rule_id}/ → delete rule
```

Serialization uses `BasePolymorphicSerializer` with `phase_rule_type_registry` as the registry.

### Anti-Patterns to Avoid

- **Calling `validate_exit_rules()` outside the Card lock transaction:** The rule check must happen inside the `select_for_update` block. Doing it before acquiring the lock allows a race condition where the card's data changes between validation and save.
- **Querying field names inside validate_exit() on every transition:** `RequiredFieldRuleType.get_error_payload()` queries the Field table. This only runs when validation fails, so it is not a hot path — acceptable. Do not eagerly load field names for passing rules.
- **Using `Phase.field_visibility` to block writes, not just reads:** The visibility config hides fields from the card detail view. It does not prevent setting those field values via the API — that would be over-engineering and contradicts the UX decision (hidden = not shown, not write-locked).
- **Registering PhaseRuleType without `ModelInstanceMixin`:** `specific_iterator` requires both `PolymorphicContentTypeMixin` on the model and `ModelInstanceMixin` on the type. Missing the latter breaks `get_by_model()` lookups at runtime.
- **Forgetting `content_type` FK on PhaseRule:** `PolymorphicContentTypeMixin.__init__` raises `AttributeError` if `content_type` field is not present on the model class. The field must exist in the migration.
- **Making `RequiredFieldRule.field_id` a FK to `Field`:** Pipe fields are registered in `field_type_registry` and are user-created fields. The field ID is an integer stored as a key in `Card.data`. Storing it as a plain `PositiveIntegerField` (not an FK) is correct — it avoids cascade complexity and matches how `ConnectorField` stores references.
- **Enforcing skip-phase rules only for forward moves and forgetting to check direction config:** Per the locked decision, direction is configurable per rule. A rule with `direction="forward"` only fires on forward transitions; a rule with `direction="any"` fires on both directions. The `validate_exit_rules()` method must check `rule.direction` against the transition direction before deciding whether to evaluate the rule.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Polymorphic rule subtypes | Custom `rule_type` CharField + if/else dispatch | `PolymorphicContentTypeMixin` + `WithRegistry` + `specific_iterator` | Proven, extensible pattern already in the codebase for `FieldRule`, `AutomationNode`, `Widget` |
| Rule type serialization | Custom serializer per type | `BasePolymorphicSerializer` with `phase_rule_type_registry` | Already handles `to_representation`, `to_internal_value`, OpenAPI docs automatically |
| Resolving specific subtypes efficiently | N+1 queries per rule | `specific_iterator(queryset)` from `baserow.core.db` | Batches by content type — constant number of queries regardless of rule count |
| Exception → HTTP mapping | Manual `try/except` in view | `@map_exceptions` decorator | Baserow-idiomatic; keeps views clean |
| Skip-phase validation | Client-side enforcement | Server-side `_get_intermediate_phases()` check inside `transition_card()` | Client can be bypassed; API-level enforcement is the only safe option |

**Key insight:** The `FieldRule` infrastructure in `baserow.contrib.database.field_rules` is a direct template. Reading `FieldRuleHandler`, `FieldRuleType`, `FieldRulesTypeRegistry`, and `FieldRule` from the codebase gives the complete implementation recipe. No new patterns need to be invented.

---

## Common Pitfalls

### Pitfall 1: validate_exit_rules() Called Outside the Locked Transaction
**What goes wrong:** Validation passes because the card's `data` field has values. Between validation and `card.save()`, another request updates the card and empties one of those fields. The transition commits with missing data.
**Why it happens:** The rule check is added before the `with transaction.atomic():` block or before `select_for_update`.
**How to avoid:** `validate_exit_rules(card, from_phase)` MUST be called after `Card.objects.select_for_update(of=("self",)).get(pk=card_id)` and inside the same `transaction.atomic()` block. The existing service structure in Plan 02-02 already provides the right insertion point — just add the call after the `from_phase` assignment.
**Warning signs:** Integration tests with concurrent requests pass validation but end in invalid state.

### Pitfall 2: N+1 Query When Resolving Rule Types
**What goes wrong:** Iterating `PhaseRule.objects.filter(phase=from_phase)` and calling `.specific` on each instance triggers one query per rule (one `SELECT` per concrete subtype).
**Why it happens:** Not using `specific_iterator`.
**How to avoid:** Always call `specific_iterator(qs)` from `baserow.core.db`. This batches per-content-type resolution into two queries total (one for base rules, one per distinct subtype).
**Warning signs:** Django Debug Toolbar / `django-query-counter` shows N queries where N = number of rules.

### Pitfall 3: Missing `content_type` FK in Migration
**What goes wrong:** `PolymorphicContentTypeMixin.__init__` raises `AttributeError: The attribute content_type doesn't exist` on first instantiation, crashing the app on startup.
**Why it happens:** The migration creates the `PhaseRule` table without the `content_type_id` FK column.
**How to avoid:** The migration for `PhaseRule` must include `content_type = models.ForeignKey(ContentType, ...)`. Run `makemigrations` and inspect the output before applying.
**Warning signs:** `AttributeError` on `manage.py check` or first request.

### Pitfall 4: Direction Logic Inverted or Ignored
**What goes wrong:** Rules with `direction="forward"` fire on backward transitions too, blocking legitimate reverse moves. Or rules with `direction="any"` are silently skipped on backward moves.
**Why it happens:** `validate_exit_rules()` doesn't check the direction before evaluating rules.
**How to avoid:** In `validate_exit_rules(card, from_phase, to_phase)`, pass `to_phase` as well. Compute `is_forward = to_phase.order > from_phase.order`. For each rule, skip validation if `rule.direction == "forward"` and not `is_forward`.
**Warning signs:** Admins report that backward moves are blocked when they shouldn't be.

### Pitfall 5: Hidden Fields Included in Error Payload
**What goes wrong:** `PhaseRuleViolationError.failed_rules` includes a field that the current phase has marked as hidden. The frontend tries to render an input widget for a field the user cannot see.
**Why it happens:** The rule check does not cross-reference `Phase.field_visibility`.
**How to avoid:** In `PhaseRuleHandler.validate_exit_rules()`, after collecting failed rules, filter out any `field_id` that is hidden in `from_phase.field_visibility`. This cannot happen by design if the UI enforces "hidden field cannot be required" — but the API must enforce it too as a safety net.
**Warning signs:** Frontend receives a `failed_rules` entry for a field with `field_id` that does not appear in the visible fields list.

### Pitfall 6: Retroactive Rule Application
**What goes wrong:** Creating a `RequiredFieldRule` for an existing phase causes all existing cards in that phase to fail validation immediately, even before they are moved.
**Why it happens:** Misunderstanding of when rules are applied.
**How to avoid:** Rules are only applied at transition time — when `CardService.transition_card()` is called. Creating or updating a rule never retroactively validates existing cards. This is already a locked decision ("Existing cards are not retroactively flagged") and requires no special coding — it is the natural behavior.
**Warning signs:** None, because this pitfall is about over-engineering, not under-engineering.

---

## Code Examples

### Full transition_card() with rule validation

```python
# backend/src/baserow/contrib/pipe/service.py
from decimal import Decimal
from django.db import transaction
from baserow.contrib.pipe.exceptions import CardAlreadyInPhaseError, PhaseRuleViolationError
from baserow.contrib.pipe.handler import PhaseRuleHandler
from baserow.contrib.pipe.models import Card, CardPhaseHistory, Phase
from baserow.contrib.pipe.signals import card_phase_changed

class CardService:
    @classmethod
    def transition_card(cls, user, card_id, to_phase_id):
        with transaction.atomic():
            card = Card.objects.select_for_update(of=("self",)).get(pk=card_id, trashed=False)
            to_phase = Phase.objects.get(pk=to_phase_id, pipe=card.pipe)
            from_phase = card.current_phase

            if from_phase.pk == to_phase.pk:
                raise CardAlreadyInPhaseError()

            is_forward = to_phase.order > from_phase.order

            # Check intermediate phases (skip-phase enforcement)
            intermediate = cls._get_intermediate_phases(from_phase, to_phase)
            for phase in intermediate:
                PhaseRuleHandler.validate_exit_rules(card, phase, to_phase, is_forward)

            # Check exit rules on the source phase
            PhaseRuleHandler.validate_exit_rules(card, from_phase, to_phase, is_forward)

            card.current_phase = to_phase
            card.order = Decimal("0.5")
            card.save(update_fields=["current_phase", "order", "updated_on"])
            CardPhaseHistory.objects.create(
                card=card,
                user_id=user.pk,
                user_name=user.first_name,
                event_type="phase_changed",
                metadata={
                    "from_phase_id": from_phase.pk,
                    "from_phase_name": from_phase.name,
                    "to_phase_id": to_phase.pk,
                    "to_phase_name": to_phase.name,
                }
            )
            card_phase_changed.send(
                CardService, card=card, user=user,
                from_phase=from_phase, to_phase=to_phase
            )
        return card

    @classmethod
    def _get_intermediate_phases(cls, from_phase, to_phase):
        if from_phase.order >= to_phase.order:
            return []
        return list(
            Phase.objects.filter(
                pipe=from_phase.pipe,
                order__gt=from_phase.order,
                order__lt=to_phase.order,
            ).order_by("order")
        )
```

### PhaseRuleHandler.validate_exit_rules() with direction support

```python
# backend/src/baserow/contrib/pipe/handler.py (PhaseRuleHandler)
from baserow.core.db import specific_iterator
from baserow.contrib.pipe.exceptions import PhaseRuleViolationError
from baserow.contrib.pipe.models import PhaseRule
from baserow.contrib.pipe.registries import phase_rule_type_registry

class PhaseRuleHandler:

    @classmethod
    def validate_exit_rules(cls, card, phase, to_phase, is_forward):
        qs = PhaseRule.objects.filter(phase=phase, is_active=True).select_related()
        rules = [r.specific for r in specific_iterator(qs)]
        visibility = phase.field_visibility or {}

        failed = []
        for rule in rules:
            rule_type = phase_rule_type_registry.get_by_model(rule)
            # Check direction applicability
            if rule.direction == RequiredFieldRule.DIRECTION_FORWARD and not is_forward:
                continue  # skip: rule only applies forward
            # Check visibility safety net: skip if field is hidden
            str_field_id = str(rule.field_id)
            if not visibility.get(str_field_id, True):
                continue  # field is hidden — cannot be required (UI enforces, API guards)
            if not rule_type.validate_exit(card, rule):
                failed.append(rule_type.get_error_payload(card, rule))

        if failed:
            raise PhaseRuleViolationError(failed_rules=failed)
```

### Registering in apps.py

```python
# backend/src/baserow/contrib/pipe/apps.py
class PipeConfig(AppConfig):
    name = "baserow.contrib.pipe"

    def ready(self):
        # ... existing registrations ...

        from baserow.contrib.pipe.registries import phase_rule_type_registry
        from baserow.contrib.pipe.rule_types import RequiredFieldRuleType

        phase_rule_type_registry.register(RequiredFieldRuleType())
```

---

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| Per-model `rule_type` CharField + if/else dispatch | `PolymorphicContentTypeMixin` + `WithRegistry` + registry | New rule types added without touching existing code |
| Validation in signal receiver (post-save) | Validation inside the locked `transition_card()` transaction before `card.save()` | Transaction rollback on failure — no partial state |
| Phase visibility as a frontend-only concern | `Phase.field_visibility` stored server-side, filtered in card detail serializer | Visibility config survives frontend changes; API clients also respect visibility |

**No deprecated patterns identified** — the polymorphic mixin approach is the current Baserow standard (verified from `FieldRule`, `AutomationNode`, `Widget` usages).

---

## Open Questions

1. **Where exactly is field metadata stored (field name, type) for constructing error payloads?**
   - What we know: Phase 1 established custom field types (`CurrencyFieldType`, `CPFFieldType`, etc.) registered in `field_type_registry`. Phase 2 is expected to associate pipe fields with phases (the fields are Baserow `Field` model instances linked to the pipe's internal table).
   - What's unclear: Whether pipe fields are stored in the existing `Field` table (via a Pipe-specific table) or in a separate model. If they are in `Field`, `Field.objects.get(pk=field_id)` works. If in a custom model, the query changes.
   - Recommendation: Assume Phase 2 uses the standard Baserow `Field` model linked to a Pipe-specific generated table (consistent with Baserow's field system). The planner should verify Phase 2 artifact paths for field storage and confirm before implementing `get_error_payload()`.
   - Impact: LOW — this only affects one helper method in `RequiredFieldRuleType`; the validation logic itself is unaffected.

2. **How should the `validate_exit_rules()` signature handle backward transitions for intermediate phases?**
   - What we know: The skip-phase rule states all intermediate phases' exit rules must pass. For backward moves (e.g., Phase 3 → Phase 1), phases 2 is "intermediate" but the move is backward.
   - What's unclear: Should backward moves validate intermediate phases at all? The direction config per rule (`forward` vs `any`) suggests the rule author controls this — a `direction="any"` rule on Phase 2 would fire even on backward skips.
   - Recommendation: Apply intermediate phase validation for both directions but respect each rule's `direction` setting. For backward moves, `is_forward=False` — only rules with `direction="any"` will fire on intermediate phases.

3. **Does `Phase.field_visibility` from Phase 2 use `str(field_id)` or `int(field_id)` as dict keys?**
   - What we know: JSON object keys are always strings. The plan 02-01 design shows `{str(field_id): bool}` comment notation.
   - What's unclear: Whether the Phase 2 implementation stores keys as string-IDs or if there was any drift.
   - Recommendation: The planner should standardize on `str(field_id)` keys and document this in the rule type implementation. The `validate_exit()` method must also use `str(rule.field_id)` for lookups in `card.data`.

---

## Validation Architecture

> `workflow.nyquist_validation` is not set in `.planning/config.json`. Skipping this section.

---

## Sources

### Primary (HIGH confidence — verified from live codebase)

- `backend/src/baserow/contrib/database/field_rules/models.py` — `FieldRule` model: `PolymorphicContentTypeMixin + WithRegistry + CreatedAndUpdatedOnMixin` mixin stack; `content_type` FK; `get_type_registry()` static method pattern
- `backend/src/baserow/contrib/database/field_rules/registries.py` — `FieldRuleType` abstract base with `validate_row()`, `validate_rows()`, `validate_rule()` hooks; `FieldRulesTypeRegistry(ModelRegistryMixin, CustomFieldsRegistryMixin, Registry)` structure
- `backend/src/baserow/contrib/database/field_rules/handlers.py` — `FieldRuleHandler`: `get_active_rules_with_types()`, `validate_row()`, `create_rule()`, `delete_rule()`, `_get_active_field_rule_types_filter()` Q filter pattern; `specific_iterator` usage
- `backend/src/baserow/core/mixins.py` — `PolymorphicContentTypeMixin` (line 181): `save()` sets `content_type` on first save; `WithRegistry` (line 347): `get_type()` via `get_type_registry().get_by_model(self.specific_class)`
- `backend/src/baserow/core/db.py` — `specific_iterator()`: resolves polymorphic queryset to concrete subtypes with minimum queries; documented at line 88
- `backend/src/baserow/api/polymorphic.py` — `BasePolymorphicSerializer`: `to_representation()` delegates to per-type serializer; `run_validation()` dispatches by `type` field; used for PhaseRule API
- `backend/src/baserow/contrib/pipe/models.py` — Current `Pipe` model; confirms Phase 2 `Phase.field_visibility JSONField` and `Card.data JSONField` are the storage targets
- `.planning/phases/02-core-models/02-01-PLAN.md` — Phase model definition with `field_visibility = models.JSONField(default=dict)` (line 151); confirms storage is already planned
- `.planning/phases/02-core-models/02-02-PLAN.md` — `CardService.transition_card()` design (lines 283-306); confirms insertion point for `validate_exit_rules()` call; `select_for_update(of=("self",))` pattern

### Secondary (MEDIUM confidence)

- STATE.md decision log — "select_for_update in CardService.transition_card() from day one" and "Cards must pass through each phase's exit rules — no skipping phases" decisions (cross-validated with plan 02-02 service code structure)
- CONTEXT.md (04-CONTEXT.md) — All locked decisions for Phase 4 (direction configurable per phase, hidden cannot be required, no admin overrides, same enforcement everywhere)

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all components verified from live codebase; `FieldRule` is the direct template
- Architecture patterns: HIGH — patterns traced from `FieldRuleHandler` and `CardService.transition_card()` design in Phase 2 plans
- Pitfalls: HIGH — derived from understanding the locking model, polymorphic mixin requirements, and direction/visibility interaction rules
- Open questions: MEDIUM — field storage model (Q1) depends on Phase 2 implementation not yet executed; other questions are design clarifications within Claude's discretion

**Research date:** 2026-02-25
**Valid until:** 2026-03-25 (stable Django codebase; patterns won't change)
