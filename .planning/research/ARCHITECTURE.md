# Architecture Research

**Domain:** Workflow Engine (Pipes/Phases/Cards) integrated into Baserow no-code platform
**Researched:** 2026-02-25
**Confidence:** HIGH — based on direct inspection of Baserow source code at `backend/src/baserow/` and `web-frontend/modules/`

---

## Standard Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                        Workspace (existing)                          │
├──────────────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐ ┌────────┐  │
│  │ Database │  │ Builder  │  │Automation│  │Dashboard │ │  Pipe  │  │
│  │   App    │  │   App    │  │   App    │  │   App    │ │  App   │  │  <- ApplicationType registry
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘ └───┬────┘  │
├──────────────────────────────────────────────────────────────┼───────┤
│                     Pipe Application Layer                   │       │
│  ┌────────────┐  ┌──────────────┐  ┌───────────────────┐    │       │
│  │   Phase    │  │    Card      │  │   SLA Policy       │    │       │
│  │(state node)│  │(work item)   │  │(per-phase/per-pipe)│    │       │
│  └─────┬──────┘  └──────┬───────┘  └────────┬──────────┘    │       │
│        │                │                   │               │       │
├────────┼────────────────┼───────────────────┼───────────────┼───────┤
│                  Shared Baserow Infrastructure                       │
│  ┌──────────────┐  ┌───────────────┐  ┌─────────────────────────┐   │
│  │  Field Types │  │  Automation   │  │  WebSocket / Channels   │   │
│  │  (registry)  │  │  (triggers +  │  │  (broadcast_to_group)   │   │
│  │              │  │   actions)    │  │                         │   │
│  └──────────────┘  └───────────────┘  └─────────────────────────┘   │
│  ┌──────────────┐  ┌───────────────┐  ┌─────────────────────────┐   │
│  │  Permissions │  │  Celery Tasks │  │  Notifications           │   │
│  │  (RBAC core) │  │  (job queue)  │  │  (core registry)        │   │
│  └──────────────┘  └───────────────┘  └─────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Baserow Pattern Used |
|-----------|---------------|----------------------|
| `Pipe` | Application container (workspace-level) | Extends `Application` model via `PolymorphicContentTypeMixin` |
| `PipeApplicationType` | Registers Pipe into app_type_registry, provides API URLs, init, export/import | Extends `ApplicationType` like `AutomationApplicationType` |
| `Phase` | Ordered state node within a Pipe; holds field schema, entry rules, SLA config | Own model with `OrderableMixin`, FK to `Pipe` |
| `Card` | Work item traversing phases; owns field value data | Own model with `CreatedAndUpdatedOnMixin`, FK to current `Phase` |
| `CardPhaseHistory` | Immutable log of phase transitions per card | Pattern mirrors `AutomationWorkflowHistory` (abstract base) |
| `SLAPolicy` | Time-based SLA rules scoped to a Phase or whole Pipe | Own model FK to `Phase`, evaluated by Celery beat |
| `PhaseRule` | Required-field and conditional progression gates | Mirrors `FieldRule` pattern: `PolymorphicContentTypeMixin` + registry |
| `SLACheckTask` | Periodic Celery task; marks cards late/overdue/expired | Celery beat task, same pattern as `periodic_field_update_handler` |
| `PipeHandler` | CRUD business logic for Pipes and Phases | Mirrors `AutomationHandler` / `TableHandler` |
| `CardHandler` | Card lifecycle: create, transition, archive | Business logic only; no direct DB write bypasses |
| `PipeService` | Complex orchestration (phase transition with rule validation + SLA reset + automation trigger) | Mirrors `AutomationWorkflowHandler` service pattern |
| `PipeApplicationType` (frontend) | Registers Pipe in `applicationTypes` registry | Extends `ApplicationType` in `@baserow/modules/core/applicationTypes` |
| `pipe` Nuxt module | Stores, services, pages, components for the Pipe UI | Same structure as `web-frontend/modules/automation/` |

---

## Recommended Project Structure

### Backend

```
backend/src/baserow/contrib/pipe/
├── __init__.py
├── apps.py                          # AppConfig; registers types in ready()
├── application_types.py             # PipeApplicationType(ApplicationType)
├── models.py                        # Re-exports: Pipe, Phase, Card, SLAPolicy, etc.
├── handler.py                       # PipeHandler — CRUD for Pipe + Phase
├── exceptions.py                    # PhaseDoesNotExist, CardDoesNotExist, SLAViolation...
├── constants.py                     # SLA alert tiers, card states, max lengths
├── signals.py                       # pipe_created, card_transitioned, sla_breached...
├── object_scopes.py                 # PipeObjectScopeType, PhaseObjectScopeType, CardObjectScopeType
├── operations.py                    # RBAC operation types (CreateCard, TransitionCard, etc.)
├── search_types.py                  # Card search integration
├── trash_types.py                   # Pipe and Card trash handlers
│
├── phases/
│   ├── models.py                    # Phase(OrderableMixin, HierarchicalModelMixin)
│   ├── handler.py                   # PhaseHandler
│   ├── signals.py
│   ├── object_scopes.py
│   └── operations.py
│
├── cards/
│   ├── models.py                    # Card, CardPhaseHistory
│   ├── handler.py                   # CardHandler — create, transition, archive
│   ├── service.py                   # CardService — validate rules, trigger automations, reset SLA
│   ├── signals.py                   # card_created, card_phase_changed, card_archived
│   ├── tasks.py                     # Async card operations (bulk transitions)
│   ├── operations.py
│   ├── object_scopes.py
│   └── ws/
│       └── signals.py               # WebSocket broadcasts on card events
│
├── sla/
│   ├── models.py                    # SLAPolicy, SLABreachEvent
│   ├── handler.py                   # SLAHandler — calculate deadlines, business hours
│   ├── tasks.py                     # sla_check_celery_task (Celery beat)
│   └── constants.py                 # SLAStatus: ON_TIME, LATE, OVERDUE, EXPIRED
│
├── phase_rules/
│   ├── models.py                    # PhaseRule(PolymorphicContentTypeMixin) — mirrors FieldRule
│   ├── registries.py                # phase_rule_type_registry
│   ├── handler.py                   # PhaseRuleHandler
│   └── rule_types.py                # RequiredFieldRuleType, ConditionalRuleType
│
├── fields/                          # New field types registered into field_type_registry
│   ├── field_types.py               # CurrencyFieldType, CPFCNPJFieldType, AssigneeSelectFieldType, ConnectorFieldType
│   └── models.py                    # CurrencyField, CPFCNPJField (extend Field)
│
├── views/                           # Pipe Kanban view
│   ├── view_types.py                # PipeKanbanViewType(ViewType)
│   └── models.py                    # PipeKanbanView, PipeKanbanViewFieldOptions
│
├── api/
│   ├── urls.py
│   ├── serializers.py               # PipeSerializer, PhaseSerializer, CardSerializer
│   ├── pipes/
│   │   ├── urls.py
│   │   ├── views.py                 # PipeViewSet, PhaseViewSet
│   │   └── serializers.py
│   ├── cards/
│   │   ├── urls.py
│   │   ├── views.py                 # CardViewSet, CardTransitionView
│   │   └── serializers.py
│   └── sla/
│       ├── urls.py
│       └── views.py                 # SLAPolicyViewSet
│
└── migrations/
    └── 0001_initial.py
```

### Frontend

```
web-frontend/modules/pipe/
├── module.js                        # Nuxt module registration
├── plugin.js                        # Registers applicationTypes, fieldTypes, viewTypes
├── applicationTypes.js              # PipeApplicationType extends ApplicationType
├── fieldTypes.js                    # CurrencyFieldType, CPFCNPJFieldType, etc.
├── viewTypes.js                     # PipeKanbanViewType
├── routes.js
├── realtime.js                      # WebSocket event handlers (card_transitioned, sla_breached)
├── enums.js                         # CardState, SLAStatus, PhaseRuleType
│
├── store/
│   ├── pipe.js                      # Pipe + Phase list state
│   ├── card.js                      # Card list + active card state
│   └── sla.js                       # SLA status per card
│
├── services/
│   ├── pipe.js                      # API calls: /api/pipe/
│   ├── card.js                      # API calls: /api/pipe/cards/
│   └── sla.js
│
├── components/
│   ├── sidebar/
│   │   └── SidebarComponentPipe.vue # Pipe list in workspace sidebar
│   ├── pipe/
│   │   ├── PipeKanbanBoard.vue      # Main kanban board (phases as columns)
│   │   ├── PhaseColumn.vue
│   │   └── CardItem.vue
│   ├── card/
│   │   ├── CardModal.vue            # Full card detail modal
│   │   ├── CardFields.vue           # Field form using existing FieldType components
│   │   ├── CardHistory.vue          # Phase transition audit trail
│   │   └── SLABadge.vue             # SLA status indicator
│   └── phase/
│       ├── PhaseRulesPanel.vue
│       └── SLAPolicyForm.vue
│
└── pages/
    ├── pipe/
    │   ├── _pipeId/
    │   │   └── index.vue            # Kanban board page
    └── card/
        └── _cardId.vue              # Card detail page (if standalone)
```

### Structure Rationale

- **`pipe/` contrib app:** Mirrors `automation/`, `builder/`, `dashboard/` — clean separation, own migration tree, registered via `apps.py`
- **`cards/service.py` vs `cards/handler.py`:** Handler does CRUD; Service orchestrates the phase transition workflow (validate rules → move card → reset SLA → fire signals → trigger automations) — matches the `AutomationWorkflowHandler` pattern
- **`sla/` submodule:** Isolated because SLA logic (business hours calculation, beat scheduling) is independently complex and testable
- **`phase_rules/` submodule:** Mirrors `field_rules/` structure exactly — extensible registry for future rule types
- **`fields/` submodule:** New field types live here but register into the global `field_type_registry` — no new registry needed
- **Frontend store split:** `pipe.js` (structural data) vs `card.js` (work item data) — different update frequencies and websocket event types

---

## Architectural Patterns

### Pattern 1: Pipe as ApplicationType

**What:** `Pipe` extends `Application` using `PolymorphicContentTypeMixin`. `PipeApplicationType` is registered in `application_type_registry`.

**When to use:** Any time a new top-level workspace item is needed. This is the mandatory entry point.

**Trade-offs:** You get workspace permissions, trash/restore, ordering, import/export, and WebSocket group subscription for free. You cannot skip this and create a standalone model — it would break permissions and workspace APIs.

**Example:**
```python
# backend/src/baserow/contrib/pipe/models.py
class Pipe(Application):
    start_form_phase = models.ForeignKey(
        "pipe.Phase",
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="start_form_pipe",
        help_text="The phase that serves as the start form for card creation.",
    )

    def get_parent(self):
        self.application_ptr.workspace = self.workspace
        return self.application_ptr

# backend/src/baserow/contrib/pipe/application_types.py
class PipeApplicationType(ApplicationType):
    type = "pipe"
    model_class = Pipe
    serializer_field_names = ["name", "phases"]
    supports_integrations = True
    import_application_priority = 0

    def get_api_urls(self):
        from .api import urls as api_urls
        return [path("pipe/", include(api_urls, namespace=self.type))]

    def init_application(self, user, application):
        # Create default "Inbox" and "Done" phases
        PipeHandler().create_default_phases(user, application)
```

### Pattern 2: Card as Owned Row (NOT a Database Row)

**What:** Cards are their own model with a field-value JSON column — they do NOT reuse `GeneratedTableModel` (database row tables). Cards are ordinary Django models with a `JSONField` for field values.

**When to use:** Required. Mixing Card data into database tables would create cross-application dependencies that break clean separation.

**Trade-offs:** Forfeits database views (grid, gallery, kanban) and formula engine for free. But those features are complex to constrain to workflow semantics and would require significant modification. The correct approach is for Phase to define a field schema (list of Field references or inline config) and Card to store values in a `data` JSONField — similar to how Builder pages store element configs.

**Example:**
```python
# backend/src/baserow/contrib/pipe/cards/models.py
class Card(CreatedAndUpdatedOnMixin, HierarchicalModelMixin, TrashableModelMixin):
    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="cards"
    )
    current_phase = models.ForeignKey(
        "pipe.Phase",
        on_delete=models.PROTECT,   # Don't lose cards when phase deleted
        related_name="cards",
        null=True, blank=True,      # null = card is archived/done
    )
    data = models.JSONField(default=dict, help_text="Field values keyed by field id")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name="created_cards"
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="assigned_cards"
    )
    sla_deadline = models.DateTimeField(null=True, blank=True)
    sla_status = models.CharField(max_length=16, default="on_time")

    def get_parent(self):
        return self.pipe
```

### Pattern 3: Phase Transition via Service Layer

**What:** Phase transitions are never done by directly setting `card.current_phase`. They always go through `CardService.transition_card()` which is the single choke point for: rule validation, SLA reset, history append, signal emission, and automation trigger dispatch.

**When to use:** Always, for any card movement between phases.

**Trade-offs:** Single point of failure but also single point of control — easier to add hooks later (SLA, audit, webhooks) without touching multiple code paths.

**Example:**
```python
# backend/src/baserow/contrib/pipe/cards/service.py
class CardService:
    def transition_card(self, user, card, target_phase):
        # 1. Permission check
        CoreHandler().check_permissions(user, TransitionCardOperationType.type, ...)

        # 2. Validate PhaseRules on current phase (exit rules)
        PhaseRuleHandler().validate_exit_rules(card, card.current_phase)

        # 3. Validate PhaseRules on target phase (entry rules)
        PhaseRuleHandler().validate_entry_rules(card, target_phase)

        with transaction.atomic():
            # 4. Record history before move
            CardPhaseHistory.objects.create(
                card=card,
                from_phase=card.current_phase,
                to_phase=target_phase,
                transitioned_by=user,
                transitioned_at=now(),
            )

            # 5. Move card
            previous_phase = card.current_phase
            card.current_phase = target_phase
            card.sla_deadline = SLAHandler().calculate_deadline(target_phase, now())
            card.sla_status = "on_time"
            card.save(update_fields=["current_phase", "sla_deadline", "sla_status"])

            # 6. Emit signal (triggers WS broadcast + automation dispatch)
            card_phase_changed.send(
                sender=card.__class__,
                card=card,
                from_phase=previous_phase,
                to_phase=target_phase,
                user=user,
            )
```

### Pattern 4: SLA Enforcement via Celery Beat

**What:** A periodic Celery task (`sla_check_celery_task`) runs on a schedule (e.g., every 5 minutes), queries all cards where `sla_deadline < now()` and `sla_status != "expired"`, and updates their status tier.

**When to use:** Required for time-based SLA governance. Do not use Django signals for time-based checks — signals are event-driven, not time-driven.

**Trade-offs:** 5-minute resolution means SLA alerts are not real-time to the second. Acceptable for business workflows. Finer resolution increases DB load.

**Example:**
```python
# backend/src/baserow/contrib/pipe/sla/tasks.py
@app.task(bind=True, queue="pipe_sla")
def sla_check_celery_task(self):
    from baserow.contrib.pipe.sla.handler import SLAHandler
    SLAHandler().evaluate_all_active_cards()

# In celery beat config, add:
# "pipe-sla-check": {
#     "task": "baserow.contrib.pipe.sla.tasks.sla_check_celery_task",
#     "schedule": crontab(minute="*/5"),
# }
```

### Pattern 5: New Field Types via Existing Registry

**What:** New field types (currency, CPF/CNPJ, assignee_select, connector) are registered into the existing `field_type_registry` in `backend/src/baserow/contrib/database/fields/registries.py`. They are NOT a separate registry.

**When to use:** For any domain-specific field type that should be reusable across database tables and pipe cards.

**Trade-offs:** These fields become available in regular Database tables too — which is actually desirable for CPF/CNPJ (common Brazilian data field). If a field type should be Pipe-only, add a `can_be_in_pipe_only` flag on the FieldType and filter accordingly.

**Example:**
```python
# backend/src/baserow/contrib/pipe/fields/field_types.py
class CurrencyFieldType(FieldType):
    type = "currency"
    model_class = CurrencyField
    allowed_fields = ["currency_code", "decimal_places"]
    serializer_field_names = ["currency_code", "decimal_places"]

    def get_serializer_field(self, instance, **kwargs):
        return serializers.DecimalField(
            max_digits=15, decimal_places=instance.decimal_places, **kwargs
        )

# backend/src/baserow/contrib/pipe/apps.py
class PipeConfig(AppConfig):
    name = "baserow.contrib.pipe"

    def ready(self):
        from baserow.contrib.database.fields.registries import field_type_registry
        from .fields.field_types import (
            CurrencyFieldType, CPFCNPJFieldType, AssigneeSelectFieldType, ConnectorFieldType
        )
        field_type_registry.register(CurrencyFieldType())
        field_type_registry.register(CPFCNPJFieldType())
        field_type_registry.register(AssigneeSelectFieldType())
        field_type_registry.register(ConnectorFieldType())

        from baserow.core.registries import application_type_registry
        from .application_types import PipeApplicationType
        application_type_registry.register(PipeApplicationType())
```

### Pattern 6: Automation Trigger on Phase Transition

**What:** When a card transitions, `card_phase_changed` signal fires. A signal receiver calls `AutomationWorkflowHandler` to dispatch any workflows that have a `PipeCardPhaseChangedTriggerNode` watching that phase.

**When to use:** Required for "phase transition automations" feature. Reuses the existing automation dispatch path entirely — no new execution engine.

**Trade-offs:** Requires defining a new trigger node type in the automation app. Alternatively, the Pipe app can fire automations directly by querying AutomationWorkflows filtered by pipe/phase and calling `start_workflow_celery_task.delay()`. The latter is simpler for v1.0.

**Example:**
```python
# backend/src/baserow/contrib/pipe/cards/ws/signals.py
@receiver(card_phase_changed)
def on_card_phase_changed(sender, card, from_phase, to_phase, user, **kwargs):
    # 1. WebSocket broadcast
    transaction.on_commit(
        lambda: broadcast_to_permitted_users.delay(
            card.pipe.workspace_id,
            ReadCardOperationType.type,
            CardObjectScopeType.type,
            card.id,
            {
                "type": "card_phase_changed",
                "card_id": card.id,
                "from_phase_id": from_phase.id if from_phase else None,
                "to_phase_id": to_phase.id if to_phase else None,
            },
            getattr(user, "web_socket_id", None),
        )
    )

    # 2. Trigger automations watching this phase transition
    transaction.on_commit(
        lambda: dispatch_pipe_automations.delay(
            card_id=card.id,
            event_type="card_phase_changed",
            payload={"from_phase_id": from_phase.id, "to_phase_id": to_phase.id},
        )
    )
```

---

## Data Flow

### Card Creation Flow

```
User submits Start Form
    |
    v
POST /api/pipe/{pipe_id}/cards/
    |
    v
CardViewSet.create()
    |
    v
CardService.create_card(user, pipe, phase, data)
    |
    +---> PhaseRuleHandler.validate_entry_rules(data, start_phase)
    |         [raise PhaseRuleViolation if required fields missing]
    |
    +---> CardHandler.create(pipe, phase, data, user)
    |         [atomic: Card.objects.create(...)]
    |
    +---> SLAHandler.initialize_card_sla(card, phase)
    |         [set card.sla_deadline from SLAPolicy]
    |
    +---> card_created.send(sender, card, user)
              [signal -> WS broadcast on commit]
              [signal -> automation dispatch on commit]
```

### Phase Transition Flow

```
User clicks "Move to next phase" on a Card
    |
    v
POST /api/pipe/cards/{card_id}/transition/
    |
    v
CardTransitionView.post()
    |
    v
CardService.transition_card(user, card, target_phase)
    |
    +---> [permission check]
    +---> PhaseRuleHandler.validate_exit_rules(card, current_phase)
    +---> PhaseRuleHandler.validate_entry_rules(card, target_phase)
    |
    +---> atomic():
    |       CardPhaseHistory.objects.create(...)
    |       card.current_phase = target_phase
    |       card.sla_deadline = SLAHandler.calculate_deadline(target_phase)
    |       card.sla_status = "on_time"
    |       card.save()
    |       card_phase_changed.send(...)
    |
    +---> on_commit:
              broadcast_to_permitted_users (WebSocket)
              dispatch_pipe_automations (Celery)
```

### SLA Evaluation Flow

```
Celery Beat (every 5 min)
    |
    v
sla_check_celery_task()
    |
    v
SLAHandler.evaluate_all_active_cards()
    |
    v
Card.objects.filter(
    current_phase__isnull=False,
    sla_deadline__lt=now(),
    sla_status__in=["on_time", "late", "overdue"]
)
    |
    v
For each card:
    new_status = compute_tier(card.sla_deadline, card.pipe.sla_policy)
    if new_status != card.sla_status:
        card.sla_status = new_status
        card.save(update_fields=["sla_status"])
        sla_breached.send(card=card, status=new_status)
        [WS broadcast on commit]
        [Notification creation]
```

### Frontend State Flow

```
WebSocket event: "card_phase_changed"
    |
    v
realtime.js handler
    |
    v
store/card.js mutation: UPDATE_CARD_PHASE
    |
    v
PipeKanbanBoard.vue re-renders via computed
    |
    +---> PhaseColumn removes CardItem from old column
    +---> PhaseColumn adds CardItem to new column
    +---> SLABadge updates if sla_status changed
```

---

## New vs. Modified Components

### New Components (create from scratch)

| Component | Location | Rationale |
|-----------|----------|-----------|
| `Pipe` model | `contrib/pipe/models.py` | New application type |
| `Phase` model | `contrib/pipe/phases/models.py` | Workflow state nodes |
| `Card` model | `contrib/pipe/cards/models.py` | Work item with JSON field values |
| `CardPhaseHistory` model | `contrib/pipe/cards/models.py` | Immutable audit log |
| `SLAPolicy` model | `contrib/pipe/sla/models.py` | Time governance config |
| `PhaseRule` model | `contrib/pipe/phase_rules/models.py` | Field entry/exit conditions |
| `PipeApplicationType` | `contrib/pipe/application_types.py` | App type registration |
| `CardService` | `contrib/pipe/cards/service.py` | Transition orchestration |
| `SLAHandler` | `contrib/pipe/sla/handler.py` | Business hours + deadline calc |
| `sla_check_celery_task` | `contrib/pipe/sla/tasks.py` | Periodic SLA sweep |
| `CurrencyFieldType` | `contrib/pipe/fields/field_types.py` | New field, existing registry |
| `CPFCNPJFieldType` | `contrib/pipe/fields/field_types.py` | New field, existing registry |
| `AssigneeSelectFieldType` | `contrib/pipe/fields/field_types.py` | New field, existing registry |
| `ConnectorFieldType` | `contrib/pipe/fields/field_types.py` | New field, existing registry |
| `PipeKanbanViewType` | `contrib/pipe/views/view_types.py` | Pipe-specific kanban |
| All pipe API ViewSets | `contrib/pipe/api/` | REST endpoints |
| All pipe signals | `contrib/pipe/*/signals.py` | Domain event bus |
| All pipe operations | `contrib/pipe/*/operations.py` | RBAC operation types |
| Frontend `pipe` Nuxt module | `web-frontend/modules/pipe/` | Complete UI layer |

### Modified Existing Components (minimal surgery)

| Component | File | Change |
|-----------|------|--------|
| `INSTALLED_APPS` | `backend/src/baserow/config/settings/base.py` | Add `baserow.contrib.pipe` |
| Celery beat schedule | `backend/src/baserow/config/celery.py` | Add `sla_check_celery_task` schedule |
| Nuxt `nuxt.config.js` | `web-frontend/nuxt.config.js` | Register `pipe` module |
| `field_type_registry` | *(no file change)* | New types registered in `pipe/apps.py` |
| `application_type_registry` | *(no file change)* | New type registered in `pipe/apps.py` |

**Critical insight:** The registry/plugin architecture means most integration points require ZERO changes to existing files — new types self-register via `apps.py ready()`. The only mandatory file modifications are `INSTALLED_APPS` and the Celery beat config.

---

## Integration Points

### Integration: Pipe Cards with Existing Automation

Cards trigger automation workflows via `card_phase_changed` signal. Two integration approaches for v1.0:

**Approach A (recommended for v1.0):** Direct Celery dispatch. On `card_phase_changed`, query `AutomationWorkflow` records that have been configured to watch that pipe/phase combination (stored in a `PipeAutomationConfig` join table or as a trigger node). Call `start_workflow_celery_task.delay(workflow_id, event_payload)` directly.

**Approach B (v1.1+):** Add a `LocalPipeCardPhaseChangedTriggerNode` to the automation node type registry. This allows the visual automation builder to create workflows triggered by card transitions. Requires changes to the automation app's node registry.

Approach A is simpler, avoids modifying `automation/` code in v1.0, and can be upgraded to Approach B later without breaking existing configurations.

### Integration: Pipe with Existing Permission System

Pipe follows the identical RBAC model:

```python
# contrib/pipe/object_scopes.py
class PipeObjectScopeType(ObjectScopeType):
    type = "pipe"
    model_class = Pipe

class CardObjectScopeType(ObjectScopeType):
    type = "pipe_card"
    model_class = Card

# contrib/pipe/operations.py
class CreateCardOperationType(OperationType):
    type = "pipe.card.create"
    object_scope_name = PipeObjectScopeType.type

class TransitionCardOperationType(OperationType):
    type = "pipe.card.transition"
    object_scope_name = CardObjectScopeType.type
```

No changes to existing permission manager required — new operation types auto-register.

### Integration: Pipe WebSocket with Existing Channels Infrastructure

Pipe uses `broadcast_to_permitted_users` (already imported by `automation/workflows/ws/signals.py`). No changes to the WebSocket infrastructure required — pipe cards join the same workspace channel group. The event type string differentiates the message (e.g., `"type": "card_phase_changed"`).

### Integration: New Field Types with Existing Field Registry

Field types registered in `field_type_registry` become available in ALL application types (Database tables, Builder forms, and Pipe phases). This is the correct behavior — `CurrencyField` and `CPFCNPJField` are general-purpose improvements, not Pipe-only.

The `AssigneeSelectField` may need a `can_be_in_pipe_only = True` class attribute if you want to restrict it to Pipe phases only (where user context makes sense). However, it could reasonably be a general collaborator field.

### Integration: SLA with Notification System

When SLA tier changes, use `core/notifications/` to send notifications. The existing `NotificationHandler` and `NotificationTypeRegistry` accept new notification types without changes:

```python
# contrib/pipe/sla/notification_types.py
class SLABreachedNotificationType(NotificationType):
    type = "pipe_sla_breached"

# In SLAHandler.evaluate_all_active_cards():
NotificationHandler().create_notification_for_users(
    notification_type=SLABreachedNotificationType.type,
    recipients=[card.assignee, card.created_by],
    data={"card_id": card.id, "sla_status": new_status},
)
```

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| `pipe` ↔ `core` | Direct imports — `Application`, `Job`, `Notification`, `Permission` | Acceptable; core is the shared foundation |
| `pipe` ↔ `database` | Only via `field_type_registry` (shared field types) | Do NOT import `Table`, `Row`, or `View` from database — maintain separation |
| `pipe` ↔ `automation` | Signal-based + Celery task dispatch | Pipe fires signals; automation consumes them. Pipe must NOT import AutomationWorkflowHandler directly in v1.0 |
| `pipe` cards ↔ `pipe` sla | Via `card_phase_changed` signal and Celery beat | SLA module is a consumer of card events, not coupled |

---

## Suggested Build Order (Dependency-Driven)

```
Phase 1: Foundation
    Pipe model + PipeApplicationType
    Phase model + PhaseHandler
    Migration + INSTALLED_APPS + API URLs
    PipeApplicationType (frontend)
    └── Depends on: nothing new

Phase 2: Cards
    Card model + CardHandler
    CardPhaseHistory model
    CardService.create_card()
    Card REST API (CRUD)
    WebSocket signals for card events
    └── Depends on: Phase 1

Phase 3: New Field Types
    CurrencyField, CPFCNPJField, AssigneeSelectField
    Register into field_type_registry
    Frontend field type components
    └── Depends on: Phase 1 (apps.py registration pattern)

Phase 4: Phase Rules + Transition Validation
    PhaseRule model + registry
    RequiredFieldRuleType
    CardService.transition_card() with validation
    └── Depends on: Phase 2, Phase 3

Phase 5: SLA Governance
    SLAPolicy model
    SLAHandler (business hours calculation)
    sla_check_celery_task (Celery beat)
    SLA status on Card
    Notification integration
    └── Depends on: Phase 2

Phase 6: Phase Transition Automations
    card_phase_changed signal → automation dispatch
    PipeAutomationConfig (link workflow to phase)
    └── Depends on: Phase 4, existing automation app

Phase 7: Kanban View
    PipeKanbanViewType
    Frontend: PipeKanbanBoard, PhaseColumn, CardItem
    └── Depends on: Phase 2, Phase 5 (SLABadge)
```

**Why this order:**
- Field types (Phase 3) can be built in parallel with Cards (Phase 2) since both only depend on Phase 1
- Phase Rules (Phase 4) must come after Cards exist to validate against
- SLA (Phase 5) needs Cards to exist to track deadlines on
- Automations (Phase 6) need transition to be defined and working (Phase 4)
- Kanban (Phase 7) is the delivery surface — needs everything underneath it

---

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 0-1k users | Single Celery worker, default SLA beat interval (5 min), JSONField for card data is fine |
| 1k-100k users | Dedicated `pipe_sla` Celery queue, index `card.sla_deadline` + `card.current_phase`, partition `CardPhaseHistory` by pipe_id if rows > 10M |
| 100k+ users | Consider sharding card data by pipe_id, move SLA evaluation to streaming (pg_notify) instead of polling, add read replicas for kanban board queries |

### Scaling Priorities

1. **First bottleneck:** `sla_check_celery_task` full-table scan on `Card` — fix with composite index `(sla_deadline, sla_status, current_phase_id)` from day one
2. **Second bottleneck:** Kanban board query (all cards for a pipe, grouped by phase) — fix with `select_related("current_phase")` and per-phase pagination

---

## Anti-Patterns

### Anti-Pattern 1: Reusing Database Rows for Cards

**What people do:** Store card data as rows in a `GeneratedTableModel` table, linking the Pipe to a Database.

**Why it's wrong:** `GeneratedTableModel` tables are dynamically created per-table, have DDL migrations for every field change, and are tightly coupled to the database application type. Card field values change frequently (user form fill) but card schema (which fields exist) changes rarely. Using JSONField for values avoids schema migrations per field change and keeps Pipe cleanly separated.

**Do this instead:** `Card.data = JSONField(default=dict)`. Phase schema defines which field IDs are valid. Validation happens in `CardService` using `field_type_registry` for type coercion.

### Anti-Pattern 2: Directly Importing `automation` App from `pipe` App

**What people do:** Import `AutomationWorkflow`, `AutomationWorkflowHandler`, or automation signals directly in `pipe/cards/service.py` to trigger workflows.

**Why it's wrong:** Creates a circular or hard dependency from `pipe` to `automation`. If automation is refactored or disabled, pipe breaks. Violates the clean separation of contrib apps.

**Do this instead:** Have `pipe` emit a domain signal (`card_phase_changed`). Have a separate glue module (e.g., `contrib/pipe/automation_integration.py` or a receiver in `automation/nodes/receivers.py`) that listens to the signal and dispatches automation. `pipe` never needs to know about `automation`.

### Anti-Pattern 3: Implementing SLA in Django Signals

**What people do:** On `card_phase_changed`, immediately check all existing cards' SLA status in the signal handler.

**Why it's wrong:** Signals fire synchronously during the `card.save()` transaction. A full-table SLA scan in a signal handler causes transaction timeouts and deadlocks at scale.

**Do this instead:** Use Celery beat for periodic SLA sweeps. Signals only update the single card's `sla_deadline`. The periodic task finds all cards that have crossed a tier boundary.

### Anti-Pattern 4: Creating a New Field Registry for Pipe-Specific Fields

**What people do:** Create a `pipe_field_type_registry` separate from `field_type_registry` because "these fields are for pipes."

**Why it's wrong:** Duplicates the entire field infrastructure. The `field_type_registry` already handles serialization, filtering, validation, import/export, and formula integration for all field types. New field types get all this for free.

**Do this instead:** Register new field types into `field_type_registry` from `pipe/apps.py`. If a field should be restricted to pipe context only, add a class-level flag and filter in the field list API for pipes.

### Anti-Pattern 5: Skipping PhaseRuleHandler for Direct Card Saves

**What people do:** Set `card.current_phase = target_phase; card.save()` directly in a viewset, bypassing `CardService.transition_card()`.

**Why it's wrong:** Bypasses SLA reset, history recording, rule validation, and automation dispatch. Cards can end up in inconsistent states.

**Do this instead:** ALL card state changes go through `CardService`. Make the viewset call the service, never manipulate the model directly.

---

## Sources

- Direct inspection of `backend/src/baserow/contrib/automation/` (application_types.py, models.py, workflows/models.py, nodes/models.py, history/models.py, workflows/tasks.py, workflows/ws/signals.py)
- Direct inspection of `backend/src/baserow/contrib/database/` (application_types.py, models.py, table/models.py, rows/handler.py, rows/models.py, field_rules/models.py, fields/field_types.py, views/view_types.py)
- Direct inspection of `backend/src/baserow/core/` (models.py, registries.py, mixins.py, jobs/models.py, notifications/)
- Direct inspection of `premium/backend/src/baserow_premium/views/` (view_types.py, models.py — KanbanViewType pattern)
- Direct inspection of `premium/backend/src/baserow_premium/fields/field_types.py` (AIFieldType pattern)
- Direct inspection of `web-frontend/modules/automation/` (applicationTypes.js, store/, realtime.js)

---
*Architecture research for: Pipefy-style workflow engine on Baserow*
*Researched: 2026-02-25*
