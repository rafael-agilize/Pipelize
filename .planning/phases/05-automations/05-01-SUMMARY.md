---
phase: 05-automations
plan: "01"
subsystem: pipe-automation
tags: [automation, triggers, signal, service-types, node-types, data-provider, migration]
dependency_graph:
  requires:
    - pipe.signals.card_phase_changed (already exists from Phase 2)
    - baserow.contrib.automation.nodes.node_types.AutomationNodeTriggerType
    - baserow.contrib.automation.nodes.models.AutomationTriggerNode
    - baserow.contrib.automation.data_providers.data_provider_types.AutomationDataProviderType
    - baserow.core.services.registries.TriggerServiceTypeMixin
  provides:
    - PipeCardEntersPhaseTriggerServiceType (registered in service_type_registry)
    - PipeCardLeavesPhaseTriggerServiceType (registered in service_type_registry)
    - OnCardEntersPhaseTriggerNodeType (registered in automation_node_type_registry)
    - OnCardLeavesPhaseTriggerNodeType (registered in automation_node_type_registry)
    - PipeCardDataProviderType (registered in automation_data_provider_type_registry)
  affects:
    - PipeConfig.ready() registration order
    - card_phase_changed signal receiver connections
tech_stack:
  added: []
  patterns:
    - TriggerServiceTypeMixin pattern (same as LocalBaserowRowsSignalServiceType)
    - AutomationNodeTriggerType + service_type pairing
    - transaction.on_commit signal receiver wrapping
key_files:
  created:
    - backend/src/baserow/contrib/pipe/automation/__init__.py
    - backend/src/baserow/contrib/pipe/automation/services/__init__.py
    - backend/src/baserow/contrib/pipe/automation/services/models.py
    - backend/src/baserow/contrib/pipe/automation/service_types.py
    - backend/src/baserow/contrib/pipe/automation/models.py
    - backend/src/baserow/contrib/pipe/automation/node_types.py
    - backend/src/baserow/contrib/pipe/automation/data_providers.py
    - backend/src/baserow/contrib/pipe/migrations/0011_pipe_automation_nodes.py
  modified:
    - backend/src/baserow/contrib/pipe/apps.py
decisions:
  - "[05-01]: Service types registered BEFORE node types in PipeConfig.ready() — after_register() calls start_listening() which requires service_type_registry to already have the service type"
  - "[05-01]: card_phase_changed imported inside methods (not at module level) — avoids circular imports between pipe.signals and pipe.automation.service_types"
  - "[05-01]: Recursion depth cap at 3 with logger.warning — prevents infinite loops when update-fields action triggers another card transition"
  - "[05-01]: Wildcard phase support via Q(phase__isnull=True) | Q(phase=target_phase) — allows admins to trigger on any phase transition"
metrics:
  duration_minutes: 4
  completed_date: "2026-02-26"
  tasks_completed: 2
  files_changed: 9
---

# Phase 5 Plan 1: Pipe Automation Trigger Nodes Summary

**One-liner:** Phase-transition triggers wired to card_phase_changed signal via TriggerServiceTypeMixin pattern with wildcard phase support and recursion depth cap.

## What Was Built

Registered four new automation types in Baserow's automation engine that enable admins to configure automations firing when cards enter or leave specific phases:

1. **Service Models** (`PipeCardEntersPhaseTriggerService`, `PipeCardLeavesPhaseTriggerService`) — Polymorphic Service subclasses carrying `pipe` FK and nullable `phase` FK (wildcard when NULL).

2. **Service Types** (`PipeCardEntersPhaseTriggerServiceType`, `PipeCardLeavesPhaseTriggerServiceType`) — `TriggerServiceTypeMixin` implementations that:
   - Connect to `card_phase_changed` signal via `transaction.on_commit`
   - Filter services by `pipe=card.pipe` and `Q(phase__isnull=True) | Q(phase=target_phase)` (wildcard OR specific)
   - Enforce recursion depth cap of 3 with `logger.warning` on cap hit
   - Pass rich card context payload (`card`, `pipe`, `from_phase`, `to_phase`, `_dispatch_depth`, `event_type`) to `on_event`

3. **Node Models** (`OnCardEntersPhaseTriggerNode`, `OnCardLeavesPhaseTriggerNode`) — Minimal `AutomationTriggerNode` subclasses (zero extra fields, configuration lives on Service models).

4. **Node Types** (`OnCardEntersPhaseTriggerNodeType`, `OnCardLeavesPhaseTriggerNodeType`) — `AutomationNodeTriggerType` subclasses pairing node models with their service types. `after_register()` automatically calls `start_listening()` (inherited behavior).

5. **Data Provider** (`PipeCardDataProviderType`) — `AutomationDataProviderType` that resolves template variables like `get("pipe_card.card.card_number")` or `get("pipe_card.phase.name")` from `dispatch_context.event_payload`, making full card context available to action nodes (email, Slack, HTTP webhook, update fields).

6. **Migration 0011** — Creates all four new tables with proper parent link OneToOneFields (`service_ptr` for service models, `automationnode_ptr` for node models).

7. **PipeConfig.ready() update** — Registers service types first, then node types (critical order), then data provider.

## Verification Results

All 5 verification checks passed:
- `service_type_registry.get("pipe_card_enters_phase")` returns service type
- `service_type_registry.get("pipe_card_leaves_phase")` returns service type
- `automation_node_type_registry.get("pipe_card_enters_phase")` returns node type
- `automation_node_type_registry.get("pipe_card_leaves_phase")` returns node type
- `automation_data_provider_type_registry.get("pipe_card")` returns data provider
- `card_phase_changed` has 3 receivers connected (2 new + 1 existing)
- Migration 0011 applied cleanly
- `build_card_context_payload` returns correct dict with all required keys

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | 0e134d9c5 | Create pipe automation service models and service types |
| 2 | cc83c0443 | Add trigger node types, data provider, migration, and register in PipeConfig |

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check

- [x] `backend/src/baserow/contrib/pipe/automation/__init__.py` exists
- [x] `backend/src/baserow/contrib/pipe/automation/services/models.py` exists with `PipeCardEntersPhaseTriggerService`
- [x] `backend/src/baserow/contrib/pipe/automation/service_types.py` exists with `PipeCardEntersPhaseTriggerServiceType`
- [x] `backend/src/baserow/contrib/pipe/automation/models.py` exists with `OnCardEntersPhaseTriggerNode`
- [x] `backend/src/baserow/contrib/pipe/automation/node_types.py` exists with `OnCardEntersPhaseTriggerNodeType`
- [x] `backend/src/baserow/contrib/pipe/automation/data_providers.py` exists with `PipeCardDataProviderType`
- [x] `backend/src/baserow/contrib/pipe/migrations/0011_pipe_automation_nodes.py` exists
- [x] `backend/src/baserow/contrib/pipe/apps.py` updated with all registrations
- [x] Commit 0e134d9c5 exists
- [x] Commit cc83c0443 exists

## Self-Check: PASSED
