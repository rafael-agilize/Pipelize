---
phase: 05-automations
plan: "02"
subsystem: pipe-sla-automation
tags: [automation, sla, triggers, celery, once-only-firing, migration, PipeAutomationConfig]
dependency_graph:
  requires:
    - PipeCardEntersPhaseTriggerServiceType (05-01)
    - PipeCardLeavesPhaseTriggerServiceType (05-01)
    - baserow.contrib.automation.nodes.node_types.AutomationNodeTriggerType
    - baserow.contrib.automation.nodes.models.AutomationTriggerNode
    - baserow.core.services.registries.TriggerServiceTypeMixin
  provides:
    - SLALateTriggerServiceType (registered in service_type_registry as "sla_card_late")
    - SLAExpiredTriggerServiceType (registered in service_type_registry as "sla_card_expired")
    - SLALateTriggerNodeType (registered in automation_node_type_registry as "sla_card_late")
    - SLAExpiredTriggerNodeType (registered in automation_node_type_registry as "sla_card_expired")
    - PipeAutomationConfig (atomic once-only SLA firing via select_for_update)
    - dispatch_pipe_sla_automations (callable from Phase 3 SLA Celery sweep)
    - reset_pipe_automation_config_on_transition (Pitfall 6 prevention)
  affects:
    - PipeConfig.ready() registration order (SLA service types before node types)
    - Phase 3 SLA Celery task (can now call dispatch_pipe_sla_automations)
    - CardService.transition_card() (should call reset_pipe_automation_config_on_transition)
tech_stack:
  added: []
  patterns:
    - TriggerServiceTypeMixin pattern (programmatic dispatch, no signal needed for SLA triggers)
    - select_for_update + get_or_create for atomic once-only check-and-set
    - Late-then-expired sequential firing when card skips directly to expired
key_files:
  created:
    - backend/src/baserow/contrib/pipe/automation/tasks.py
    - backend/src/baserow/contrib/pipe/migrations/0012_sla_automation_nodes.py
  modified:
    - backend/src/baserow/contrib/pipe/automation/models.py
    - backend/src/baserow/contrib/pipe/automation/services/models.py
    - backend/src/baserow/contrib/pipe/automation/service_types.py
    - backend/src/baserow/contrib/pipe/automation/node_types.py
    - backend/src/baserow/contrib/pipe/apps.py
decisions:
  - "[05-02]: SLA trigger service types use programmatic dispatch (no signal) — SLA events originate from Celery sweep, not Django signals"
  - "[05-02]: PipeAutomationConfig.card_id is PositiveIntegerField (not FK) — avoids cascade complexity, consistent with ConnectorField pattern"
  - "[05-02]: dispatch_pipe_sla_automations wraps in transaction.atomic() with select_for_update — guarantees once-only firing under concurrent Celery workers"
  - "[05-02]: reset_pipe_automation_config_on_transition resets late_fired but NOT expired_fired — phase SLA is per-phase, pipe SLA is cumulative"
  - "[05-02]: Card skips late-to-expired scenario handled inside dispatch_pipe_sla_automations for expired path — fires late trigger first then expired"
metrics:
  duration_minutes: 6
  completed_date: "2026-02-26"
  tasks_completed: 2
  files_changed: 7
---

# Phase 5 Plan 2: SLA Automation Trigger Nodes Summary

**One-liner:** SLA late/expired trigger nodes with PipeAutomationConfig atomic once-only firing and Celery dispatch helper.

## What Was Built

Registered two new SLA automation trigger types in Baserow's automation engine that enable admins to configure automations firing when cards breach phase-level (late) or pipe-level (expired) SLA deadlines:

1. **PipeAutomationConfig model** — Per-card Django model with `card_id` (PositiveIntegerField), `pipe` FK, `late_fired` (BooleanField), `expired_fired` (BooleanField), and `unique_together=(card_id, pipe)`. Provides the state tracking necessary to prevent re-firing on every SLA Celery poll cycle.

2. **SLA Service Models** (`SLALateTriggerService`, `SLAExpiredTriggerService`) — Polymorphic Service subclasses carrying a `pipe` FK (no phase FK — SLA triggers fire at pipe level, phase determined from card's current_phase at fire time).

3. **SLA Service Types** (`SLALateTriggerServiceType`, `SLAExpiredTriggerServiceType`) — `TriggerServiceTypeMixin` implementations that:
   - Use programmatic dispatch (no signal connection) — SLA events originate from the Phase 3 Celery sweep, not Django signals
   - Provide `dispatch_sla_event(card, pipe, deadline, breach_time, time_exceeded)` method
   - Build rich payloads via `build_sla_payload` helper (card context + SLA timing: deadline, breach_time, time_exceeded as "2h 30m")

4. **SLA Node Models** (`SLALateTriggerNode`, `SLAExpiredTriggerNode`) — Minimal `AutomationTriggerNode` subclasses (zero extra fields).

5. **SLA Node Types** (`SLALateTriggerNodeType`, `SLAExpiredTriggerNodeType`) — `AutomationNodeTriggerType` subclasses pairing node models with their service types. `type = "sla_card_late"` and `type = "sla_card_expired"` respectively.

6. **dispatch_pipe_sla_automations** — Standalone helper function in `tasks.py`:
   - Wraps everything in `transaction.atomic()` with `select_for_update` on PipeAutomationConfig
   - For `sla_status="late"`: checks late_fired, fires late trigger, sets late_fired=True
   - For `sla_status="expired"`: fires late first (if not already fired — card skipped to expired), then fires expired trigger
   - Returns early (idempotent) if already fired — safe for retry scenarios

7. **reset_pipe_automation_config_on_transition** — Resets `late_fired=False` when a card transitions phases, re-enabling the phase SLA trigger for the new phase. Does NOT reset `expired_fired` (pipe-level SLA is cumulative).

8. **Migration 0012** — Creates PipeAutomationConfig table, SLALateTriggerService, SLAExpiredTriggerService, SLALateTriggerNode, SLAExpiredTriggerNode with proper parent links and unique_together constraint.

9. **PipeConfig.ready() update** — Registers SLA service types after phase trigger service types, before SLA node types (critical registration order preserved).

## Verification Results

All verification checks passed:
- `service_type_registry.get("sla_card_late")` returns SLALateTriggerServiceType
- `service_type_registry.get("sla_card_expired")` returns SLAExpiredTriggerServiceType
- `automation_node_type_registry.get("sla_card_late")` returns SLALateTriggerNodeType
- `automation_node_type_registry.get("sla_card_expired")` returns SLAExpiredTriggerNodeType
- All 4 triggers from both plans (enters_phase, leaves_phase, sla_late, sla_expired) verified registered
- PipeAutomationConfig has unique_together on (card_id, pipe)
- dispatch_pipe_sla_automations and reset_pipe_automation_config_on_transition importable
- Migration 0012 applied cleanly

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | a2e9ce55d | Create SLA trigger service models, service types, PipeAutomationConfig, and dispatch task |
| 2 | 207f36846 | Add SLA trigger node types, migration 0012, and register in PipeConfig.ready() |

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check

- [x] `backend/src/baserow/contrib/pipe/automation/models.py` contains `PipeAutomationConfig`
- [x] `backend/src/baserow/contrib/pipe/automation/services/models.py` contains `SLALateTriggerService`
- [x] `backend/src/baserow/contrib/pipe/automation/service_types.py` contains `SLALateTriggerServiceType`
- [x] `backend/src/baserow/contrib/pipe/automation/node_types.py` contains `SLALateTriggerNodeType`
- [x] `backend/src/baserow/contrib/pipe/automation/tasks.py` exists with `dispatch_pipe_sla_automations`
- [x] `backend/src/baserow/contrib/pipe/migrations/0012_sla_automation_nodes.py` exists
- [x] `backend/src/baserow/contrib/pipe/apps.py` updated with SLA registrations
- [x] Commit a2e9ce55d exists
- [x] Commit 207f36846 exists

## Self-Check: PASSED
