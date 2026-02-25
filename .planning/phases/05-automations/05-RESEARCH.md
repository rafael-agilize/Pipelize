# Phase 5: Automations - Research

**Researched:** 2026-02-25
**Domain:** Baserow automation engine — trigger node integration, signal dispatch, recursion prevention, SLA breach automation
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Trigger Scope & Targeting
- Triggers support both specific phase targeting AND an "any phase" wildcard option
- Automations are scoped per-pipe only — cross-pipe automations are out of scope
- Configuration happens inside Baserow's existing automation builder — pipe triggers appear alongside existing triggers in the same UI
- Trigger payload includes from/to phase direction (origin and destination phases available as context)

#### Loop Prevention
- Recursion depth cap of 3 levels (original trigger + 2 chained reactions)
- Fixed system-wide constant — not configurable per pipe
- When depth cap is hit: skip the trigger and log a visible warning in automation run history so admin can see it was blocked

#### Card Context Payload
- Rich payload: all card fields, current phase, from/to phase, SLA status, assignee, card number
- "Update fields" action can modify the triggering card's own fields (loop prevention handles recursion)
- Card field values available as template variables in email/Slack/webhook actions (e.g., `{{card.name}}`, `{{phase.name}}`)
- Webhook action sends full card payload + event metadata in JSON body (no field picker)

#### SLA Trigger Timing
- "Card Late" and "Card Expired" are separate trigger types (two distinct types, not one with filter)
- Each fires once only when first detected — never re-fires for the same breach
- If a card skips "late" and goes directly to "expired", both triggers fire in sequence (late then expired)
- SLA trigger payload includes: deadline datetime, breach datetime, time exceeded (duration)

### Claude's Discretion
- Signal/event dispatch mechanism between pipe transitions and automation engine
- Exact trigger type registration pattern within Baserow's automation registry
- PipeAutomationConfig join model schema
- Celery task structure for SLA automation dispatch
- Internal tracking of "already fired" state for once-only SLA triggers

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| AUTO-01 | New trigger: "Card enters phase" fires when a card transitions into a specific phase | `OnCardEntersPhaseTriggerNode` + service type using `card_phase_changed` Django signal; `start_listening` connects to signal on registration |
| AUTO-02 | New trigger: "Card leaves phase" fires when a card transitions out of a phase | `OnCardLeavesPhaseTriggerNode` + same signal, `from_phase_id` used to filter instead of `to_phase_id` |
| AUTO-03 | New trigger: "Card late" fires when a card's phase SLA is breached | `SLALateTriggerNode` + `PipeAutomationConfig` `late_fired` flag; dispatched from SLA Celery task |
| AUTO-04 | New trigger: "Card expired" fires when a card's pipe SLA is breached | `SLAExpiredTriggerNode` + `PipeAutomationConfig` `expired_fired` flag; dispatched from SLA Celery task |
| AUTO-05 | Existing automation actions (email, Slack, HTTP, update fields) work with pipe card context | `PipeCardDataProviderType` registered in `automation_data_provider_type_registry`; payload injected via `AutomationDispatchContext.event_payload` |
</phase_requirements>

## Summary

Phase 5 wires pipe card phase-transition events and SLA breach events into Baserow's existing automation engine as **first-class trigger node types**. The automation engine already has a well-established extension pattern: a `ServiceType` (in `integrations`) paired with an `AutomationNodeType` (in `automation/nodes`) is all that is needed to introduce a new trigger. Signal-based dispatch is the canonical approach — `LocalBaserowRowsSignalServiceType` demonstrates the complete pattern: `start_listening` connects a Django signal handler, `_signal_receiver` wraps the handler in `transaction.on_commit`, and `on_event` (injected by `AutomationNodeTriggerType.after_register`) routes matching services to `AutomationWorkflowHandler.async_start_workflow`.

For phase-transition triggers (AUTO-01, AUTO-02), a new `card_phase_changed` signal must be added to `pipe/signals.py` and emitted by `CardService.transition_card` (Phase 2). A `PipeCardPhaseTriggerServiceType` (or two sibling types) connects to that signal and filters by `pipe_id`, `phase_id` (or wildcard), and direction (enter vs. leave). The event payload is a rich dict of card context, delivered via `AutomationDispatchContext.event_payload`.

For SLA triggers (AUTO-03, AUTO-04), the existing SLA Celery task (Phase 3) must call a new `dispatch_pipe_sla_automations` helper that queries active SLA trigger nodes, checks a `PipeAutomationConfig` "already fired" flag per card, fires `AutomationWorkflowHandler.async_start_workflow`, and marks the flag to prevent re-fire. Recursion prevention requires a `dispatch_depth` counter passed via `event_payload` metadata and checked in `PipeCardPhaseTriggerServiceType.on_event` before routing to the workflow handler.

**Primary recommendation:** Follow the `LocalBaserowRowsSignalServiceType` pattern exactly — create one `ServiceType` per trigger type inside `baserow/contrib/integrations/pipe/`, pair each with a minimal `AutomationTriggerNode` model and `AutomationNodeTriggerType` subclass in `baserow/contrib/pipe/automation/`, register both in `PipeConfig.ready()`, and keep all pipe-automation glue inside the pipe contrib module to avoid coupling.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Django Signals | Built-in | `card_phase_changed` event bus between pipe and automation | Zero-dependency, transaction-safe with `on_commit`, matches existing rows_created/updated pattern |
| Celery | Existing (`automation_workflow` queue) | Async workflow execution via `start_workflow_celery_task` | Already in use; `async_start_workflow` delegates here |
| Django ORM | Built-in | `PipeAutomationConfig` join model for once-only SLA tracking | Transactionally safe with `select_for_update` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `transaction.on_commit` | Django built-in | Ensures signal handlers fire after DB commit | Always wrap signal receivers for automation triggers to prevent phantom events on rollback |
| `global_cache` (Baserow) | Internal | Rate limiting (already used by workflow handler) | Already in use; not needed for recursion depth (that should be in payload) |
| loguru | Existing | Logging recursion depth cap warnings to run history | Match existing automation logging conventions |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Django signal for `card_phase_changed` | rows_updated signal with field filter | rows_updated would create infinite loop risk — the very anti-pattern STATE.md warns against; first-class signal is correct |
| `PipeAutomationConfig` DB flag for SLA once-only | Redis/cache flag | DB is transactionally safe and survives restarts; cache could miss fires on node restart |
| Depth counter in `event_payload` dict | Thread-local or DB column | Payload dict travels with the workflow context natively through `AutomationDispatchContext`; no extra infrastructure needed |

## Architecture Patterns

### Recommended Project Structure
```
backend/src/baserow/contrib/pipe/
├── automation/
│   ├── __init__.py
│   ├── node_types.py        # PipeCardEntersTriggerNodeType, PipeCardLeavesTriggerNodeType, SLALateTriggerNodeType, SLAExpiredTriggerNodeType
│   ├── models.py            # PipeCardEntersTriggerNode, PipeCardLeavesTriggerNode, SLALateTriggerNode, SLAExpiredTriggerNode, PipeAutomationConfig
│   ├── service_types.py     # PipeCardPhaseTriggerServiceType, SLALateTriggerServiceType, SLAExpiredTriggerServiceType
│   ├── services/
│   │   ├── __init__.py
│   │   └── models.py        # PipeCardPhaseTriggerService, SLALateTriggerService, SLAExpiredTriggerService (Service subclasses)
│   └── tasks.py             # dispatch_pipe_sla_automations Celery task
├── signals.py               # ADD card_phase_changed signal here
└── apps.py                  # Register all new node types and service types
```

### Pattern 1: Signal-Based Trigger Service Type

The canonical pattern, established by `LocalBaserowRowsSignalServiceType`:

**What:** A `ServiceType` that mixes in `TriggerServiceTypeMixin`, connects a Django signal in `start_listening`, and calls `self.on_event` in `transaction.on_commit`.

**When to use:** Any pipe event that must trigger automation workflows (phase transition, SLA breach).

**Example (based on verified source — `/backend/src/baserow/contrib/integrations/local_baserow/service_types.py` lines 2295–2348):**

```python
# In pipe/automation/service_types.py
from django.db import transaction
from baserow.core.services.registries import TriggerServiceTypeMixin, ServiceType, DispatchTypes

class PipeCardPhaseTriggerServiceType(TriggerServiceTypeMixin, ServiceType):
    type = "pipe_card_enters_phase"
    model_class = PipeCardEntersTriggerService
    dispatch_types = [DispatchTypes.EVENT]

    def start_listening(self, on_event):
        super().start_listening(on_event)
        from baserow.contrib.pipe.signals import card_phase_changed
        card_phase_changed.connect(self._signal_receiver)

    def stop_listening(self):
        from baserow.contrib.pipe.signals import card_phase_changed
        card_phase_changed.disconnect(self._signal_receiver)

    def _signal_receiver(self, sender, card, from_phase, to_phase, pipe, **kwargs):
        transaction.on_commit(
            lambda: self._handle_signal(card, from_phase, to_phase, pipe)
        )

    def _handle_signal(self, card, from_phase, to_phase, pipe):
        # Build the rich payload
        payload = build_card_context_payload(card, from_phase, to_phase)
        # Find matching service instances (filter by pipe, target phase or wildcard)
        services = self.model_class.objects.filter(
            pipe=pipe
        ).filter(
            models.Q(phase__isnull=True) | models.Q(phase=to_phase)
        )
        self.on_event(services, payload)
```

### Pattern 2: AutomationNodeTriggerType Registration

**What:** A minimal subclass of `AutomationNodeTriggerType` that pairs a trigger node model with a service type.

**Example (based on verified source — `/backend/src/baserow/contrib/automation/nodes/node_types.py` lines 381–413):**

```python
# In pipe/automation/node_types.py
from baserow.contrib.automation.nodes.node_types import AutomationNodeTriggerType

class PipeCardEntersTriggerNodeType(AutomationNodeTriggerType):
    type = "pipe_card_enters_phase"
    model_class = PipeCardEntersTriggerNode
    service_type = PipeCardPhaseTriggerServiceType.type  # "pipe_card_enters_phase"
```

Registration in `PipeConfig.ready()`:
```python
# pipe/apps.py — inside ready()
from baserow.contrib.automation.nodes.registries import automation_node_type_registry
from baserow.contrib.pipe.automation.node_types import PipeCardEntersTriggerNodeType

automation_node_type_registry.register(PipeCardEntersTriggerNodeType())
```

Calling `register()` triggers `after_register()` on `AutomationNodeTriggerType`, which calls `service_type_registry.get(self.service_type).start_listening(self.on_event)` — this is what connects the signal handler automatically.

### Pattern 3: Recursion Depth Cap via Event Payload

**What:** Pass a `_dispatch_depth` integer in `event_payload`. Each trigger checks the depth before firing. If depth >= 3, log warning to history and return early.

**When to use:** Only in phase-transition triggers (AUTO-01, AUTO-02). SLA triggers are immune to recursion because updating a card field cannot retrigger an SLA breach.

**Example:**

```python
def _handle_signal(self, card, from_phase, to_phase, pipe, _dispatch_depth=0):
    if _dispatch_depth >= 3:  # PIPE_AUTOMATION_MAX_RECURSION_DEPTH = 3
        logger.warning(f"Pipe automation recursion depth cap hit for card {card.id}")
        # The on_event caller logs to run history via the existing history handler
        return

    payload = build_card_context_payload(card, from_phase, to_phase)
    payload["_dispatch_depth"] = _dispatch_depth + 1
    # ... dispatch
```

When the "update fields" action fires and triggers another transition, the new `card_phase_changed` signal fires with the same `_dispatch_depth` value incremented by 1, eventually hitting the cap.

### Pattern 4: PipeAutomationConfig Once-Only SLA Tracking

**What:** A join model `PipeAutomationConfig(card, pipe)` with boolean flags `late_fired` and `expired_fired`. The SLA Celery task checks and sets these flags atomically.

**Example:**

```python
class PipeAutomationConfig(models.Model):
    card_id = models.PositiveIntegerField(db_index=True)
    pipe = models.ForeignKey("pipe.Pipe", on_delete=models.CASCADE)
    late_fired = models.BooleanField(default=False)
    expired_fired = models.BooleanField(default=False)

    class Meta:
        unique_together = [("card_id", "pipe")]
```

In the SLA task:
```python
config, _ = PipeAutomationConfig.objects.select_for_update().get_or_create(
    card_id=card.id, pipe=pipe
)
if card_is_late and not config.late_fired:
    dispatch_late_automation(card, pipe)
    config.late_fired = True
    config.save(update_fields=["late_fired"])
if card_is_expired and not config.expired_fired:
    dispatch_expired_automation(card, pipe)
    config.expired_fired = True
    config.save(update_fields=["expired_fired"])
```

### Pattern 5: PipeCardDataProviderType for Template Variables

**What:** A new `DataProviderType` registered in `automation_data_provider_type_registry` that reads card context from `dispatch_context.event_payload`. This makes `{{card.name}}`, `{{phase.name}}`, `{{sla.time_exceeded}}` etc. available in action node formulas.

**Example (based on verified source — `/backend/src/baserow/contrib/automation/data_providers/data_provider_types.py`):**

```python
class PipeCardDataProviderType(AutomationDataProviderType):
    type = "pipe_card"

    def get_data_chunk(self, dispatch_context, path):
        payload = dispatch_context.event_payload or {}
        return get_value_at_path(payload, path)
```

Formula usage in email body: `get("pipe_card.card.name")` → resolves to the card's name field value.

### Anti-Patterns to Avoid

- **Routing through `rows_updated` signal:** Triggers recursion because updating card fields via an automation action emits `rows_updated` again, which re-fires the trigger. This is the exact anti-pattern STATE.md flags for Phase 5.
- **Cross-pipe triggers in a single service instance:** Pipe triggers must be scoped per-pipe. Never use a single global service listening to all pipe transitions — filter to `pipe_id` at query time.
- **Re-firing SLA triggers via polling:** The SLA Celery task may run frequently; without `PipeAutomationConfig` flag protection, a single card would trigger "late" automations every polling cycle.
- **Skipping `transaction.on_commit` in signal receivers:** Without it, the automation fires before the triggering DB transaction commits, risking reading stale card data or a partially committed state.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Async workflow execution | Custom task | `start_workflow_celery_task` + `async_start_workflow` | Already handles retry, locking, error history, rate limiting |
| Trigger registration lifecycle | Custom hook | `AutomationNodeTriggerType.after_register` / `before_unregister` | Automatically calls `start_listening`/`stop_listening` on service type |
| Payload serialization (email, Slack, webhook) | Custom serializer | Existing action nodes read from `dispatch_context.event_payload` | The data provider pattern provides formula resolution for free |
| Workflow run history logging | Custom logging | `AutomationHistoryHandler.create_workflow_history` | Existing; feeds the admin run history UI that the recursion cap warning must appear in |
| Rate limiting per workflow | Custom cache | `_check_is_rate_limited` in `AutomationWorkflowHandler` | Already enforced per workflow before any trigger can start a run |

**Key insight:** The automation engine is designed for extension. Every new trigger is just a `ServiceType` + `AutomationNodeType` pair. The entire execution pipeline (dispatch, history, rate limiting, formula resolution, Celery queuing) is already in place and requires zero modification.

## Common Pitfalls

### Pitfall 1: Registering Service Type Before Node Type
**What goes wrong:** `service_type_registry.get(self.service_type)` called in `AutomationNodeTriggerType.after_register` raises `ServiceTypeDoesNotExist` if the service type has not been registered first.
**Why it happens:** `PipeConfig.ready()` may call node type registration before service type registration.
**How to avoid:** In `PipeConfig.ready()`, always register service types into `service_type_registry` before registering node types into `automation_node_type_registry`.
**Warning signs:** `ServiceTypeDoesNotExist` exception at Django startup.

### Pitfall 2: Signal Handler Fires Inside Transaction
**What goes wrong:** The signal handler reads the card model before the transition DB write is committed, seeing stale pre-transition data.
**Why it happens:** Forgetting `transaction.on_commit` in `_signal_receiver`.
**How to avoid:** Always wrap the handler body: `transaction.on_commit(lambda: self._handle_signal(...))`.
**Warning signs:** Automation receives `from_phase == to_phase` or sees the old phase value.

### Pitfall 3: Missing Wildcard Phase Filter
**What goes wrong:** An "any phase" trigger (wildcard) never fires because the queryset filter always requires `phase_id = <specific_id>`.
**Why it happens:** The service model stores `phase = NULL` for wildcard but the queryset filter uses `phase=to_phase` without the `OR phase IS NULL` branch.
**How to avoid:** Always use `Q(phase__isnull=True) | Q(phase=to_phase)` in the service queryset filter.
**Warning signs:** Wildcard trigger nodes show 0 runs in run history.

### Pitfall 4: `PipeAutomationConfig` Race Condition on SLA Task
**What goes wrong:** Two concurrent SLA Celery task runs both read `late_fired=False`, both fire the automation, and both set `late_fired=True`, resulting in double-firing.
**Why it happens:** `get_or_create` without `select_for_update` is not atomic under concurrent access.
**How to avoid:** Use `select_for_update()` before the check-and-set pattern. Wrap in `atomic_with_retry_on_deadlock` (same decorator as `start_workflow_celery_task`).
**Warning signs:** Duplicate automation run history entries for the same card/event.

### Pitfall 5: Recursion Cap Not Clearing Between Independent Triggers
**What goes wrong:** A depth counter stored in a DB column or class-level variable bleeds between unrelated trigger chains.
**Why it happens:** Treating depth as global state instead of per-dispatch state.
**How to avoid:** Store `_dispatch_depth` only in `event_payload` — it travels with the specific dispatch context and is isolated per workflow run.
**Warning signs:** Legitimate second or third trigger chains are blocked even though no loop exists.

### Pitfall 6: SLA Trigger Fires for Cards That Re-Enter Phase
**What goes wrong:** A card moves to a new phase (resetting SLA), then becomes late again — but the "late" automation does not fire because `late_fired=True` was set on the first breach.
**Why it happens:** `PipeAutomationConfig` flags are never reset when a card transitions phases.
**How to avoid:** When `CardService.transition_card` fires, reset `PipeAutomationConfig.late_fired = False` for that card. Reset `expired_fired` only if the card leaves the "expired" state (pipe-level SLA reset).
**Warning signs:** Admin reports "Card Late" trigger didn't fire after a card was moved back and became late again.

## Code Examples

Verified patterns from official sources:

### Trigger Service Type — signal wiring (from `service_types.py` lines 2307–2348)
```python
# Source: backend/src/baserow/contrib/integrations/local_baserow/service_types.py

class LocalBaserowRowsSignalServiceType(TriggerServiceTypeMixin, LocalBaserowTableServiceType):
    signal: Signal = None

    def start_listening(self, on_event: Callable):
        super().start_listening(on_event)
        self.signal.connect(self._signal_receiver)

    def stop_listening(self):
        self.signal.disconnect(self._signal_receiver)

    def _signal_receiver(self, *args, **kwargs):
        transaction.on_commit(lambda: self._handle_signal(*args, **kwargs))

    def _handle_signal(self, sender, user, rows, table, model, **kwargs):
        def get_data():
            # lazy payload — only materialized if workflows exist
            ...
        self._process_event(
            self.model_class.objects.filter(table=table),
            get_data,
            user=user,
        )
```

### Node Trigger Type — registration hook (from `node_types.py` lines 302–378)
```python
# Source: backend/src/baserow/contrib/automation/nodes/node_types.py

class AutomationNodeTriggerType(AutomationNodeType):
    is_workflow_trigger = True

    def after_register(self):
        # Called automatically by automation_node_type_registry.register()
        service_type_registry.get(self.service_type).start_listening(self.on_event)
        return super().after_register()

    def on_event(self, services, event_payload=None, user=None):
        triggers = list(
            self.model_class.objects.filter(service__in=services)
            .filter(Q(workflow__state=WorkflowState.LIVE) | ...)
            .select_related("workflow__automation__workspace")
        )
        if triggers and callable(event_payload):
            event_payload = event_payload()  # lazy evaluation

        for trigger in triggers:
            AutomationWorkflowHandler().async_start_workflow(trigger.workflow, event_payload)
```

### Node Model — minimal concrete trigger node (from `models.py` lines 164–181)
```python
# Source: backend/src/baserow/contrib/automation/nodes/models.py

class AutomationTriggerNode(AutomationNode):
    class Meta:
        abstract = True

class LocalBaserowRowsCreatedTriggerNode(AutomationTriggerNode): ...
# The node model itself carries zero extra fields — configuration lives on the Service
```

### AutomationDispatchContext — event_payload access (from `automation_dispatch_context.py`)
```python
# Source: backend/src/baserow/contrib/automation/automation_dispatch_context.py

class AutomationDispatchContext(DispatchContext):
    def __init__(self, workflow, event_payload=None, ...):
        self.event_payload = event_payload
        # event_payload is available to all nodes via dispatch_context.event_payload
        # and is accessible via DataProviderType.get_data_chunk(dispatch_context, path)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Routing automation triggers via `rows_updated` | First-class trigger node types with dedicated signals | Phase 5 design decision (STATE.md) | Avoids infinite loops; each trigger is independent of row mutation signals |
| Single `AutomationHistory` model | `AutomationWorkflowHistory` with status choices (STARTED, SUCCESS, ERROR) | Migration 0014 | Run history is per-workflow and already has visibility for "blocked" events |

**Deprecated/outdated:**
- `compat_type` field: Used for backwards compatibility in serialization. Pipe trigger node types should define `type` only (no `compat_type` needed for new node types).

## Open Questions

1. **Card model structure for Phase 5**
   - What we know: Phase 2 creates `Card` and `CardService.transition_card`; this is not yet built
   - What's unclear: Exact Card model fields and their DB column names for payload serialization
   - Recommendation: Plan 05-01 should assume standard fields (`id`, `number`, `current_phase_id`) and leave payload builder as a stub to be filled once Phase 2 is complete. Phase 5 depends on Phase 4 (per roadmap), which depends on Phase 2.

2. **SLA Celery task name and structure from Phase 3**
   - What we know: Phase 3 defines the SLA Celery task; Phase 5 must call into it
   - What's unclear: Whether the SLA task is one monolithic task or multiple; exact signature
   - Recommendation: Plan 05-02 should add `dispatch_pipe_sla_automations` as a standalone helper callable from the Phase 3 task, keeping coupling minimal.

3. **Integration model for pipe trigger services**
   - What we know: `LocalBaserowRowsSignalServiceType` extends `LocalBaserowTableServiceType` which requires a `Table` FK and `Integration` FK
   - What's unclear: Pipe trigger services should point to a `Pipe` (not a `Table`). The `Service` base model has `integration = ForeignKey(Integration, null=True)`. Pipe automations may not need an integration at all.
   - Recommendation: Pipe trigger service models should inherit directly from `Service` (not `LocalBaserowTableService`), with a `pipe = ForeignKey(Pipe)` and `phase = ForeignKey(Phase, null=True)` for targeting. Set `integration_type = None`.

## Sources

### Primary (HIGH confidence)
- Direct codebase inspection — `backend/src/baserow/contrib/automation/nodes/node_types.py` — `AutomationNodeTriggerType`, `LocalBaserowRowsCreatedNodeTriggerType`, `on_event` dispatch pattern
- Direct codebase inspection — `backend/src/baserow/contrib/integrations/local_baserow/service_types.py` (lines 2295–2396) — `LocalBaserowRowsSignalServiceType`, complete signal wiring pattern
- Direct codebase inspection — `backend/src/baserow/contrib/automation/nodes/registries.py` — `AutomationNodeType`, `after_register`, `start_listening` lifecycle
- Direct codebase inspection — `backend/src/baserow/contrib/automation/automation_dispatch_context.py` — `event_payload` structure and data provider integration
- Direct codebase inspection — `backend/src/baserow/contrib/automation/workflows/handler.py` — `async_start_workflow`, `start_workflow`, rate limiting, history handler
- Direct codebase inspection — `backend/src/baserow/core/services/registries.py` (lines 567–616) — `TriggerServiceTypeMixin`, `start_listening`, `stop_listening`, `dispatch_types`
- Direct codebase inspection — `backend/src/baserow/contrib/pipe/signals.py` — existing pipe signals (phase lifecycle)
- Direct codebase inspection — `backend/src/baserow/contrib/pipe/models.py` — `Pipe`, `Phase` model structure
- Direct codebase inspection — `backend/src/baserow/contrib/automation/apps.py` — registration order, full node type list
- Direct codebase inspection — `backend/src/baserow/contrib/automation/data_providers/data_provider_types.py` — `PreviousNodeProviderType` pattern for new data provider

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries are already in use in the codebase; no new dependencies required
- Architecture: HIGH — patterns are directly verified against existing working implementations (`LocalBaserowRowsSignalServiceType`, `AutomationNodeTriggerType`)
- Pitfalls: HIGH — Pitfalls 1–4 derived from direct code analysis; Pitfall 5–6 are logical extensions of established patterns (MEDIUM for 5–6 specifically)

**Research date:** 2026-02-25
**Valid until:** 2026-03-25 (stable Baserow automation engine; 30-day window)
