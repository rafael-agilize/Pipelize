---
phase: 05-automations
verified: 2026-02-26T15:30:00Z
status: passed
score: 9/9 must-haves verified
re_verification:
  previous_status: gaps_found
  previous_score: 4/9
  gaps_closed:
    - "Recursion depth cap of 3 now functional — current_depth reads from signal kwargs (_dispatch_depth), not hardcoded to 0"
    - "SLALateTriggerNodeType fires when run_sla_sweep identifies newly-late cards and calls dispatch_pipe_sla_automations"
    - "SLAExpiredTriggerNodeType fires when run_sla_sweep identifies newly-expired cards and calls dispatch_pipe_sla_automations"
    - "PipeAutomationConfig.late_fired resets on phase transition — CardService.transition_card calls reset_pipe_automation_config_on_transition after card.save()"
  gaps_remaining: []
  regressions: []
---

# Phase 5: Automations Verification Report

**Phase Goal:** The automation engine fires when cards enter or leave phases and when SLA thresholds are breached — using first-class trigger nodes that cannot create infinite loops
**Verified:** 2026-02-26T15:30:00Z
**Status:** passed
**Re-verification:** Yes — after gap closure (plan 05-03)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|---------|
| 1 | A card_phase_changed signal dispatches to PipeCardEntersPhaseTriggerServiceType and PipeCardLeavesPhaseTriggerServiceType | VERIFIED | service_types.py lines 84 and 130: both `_signal_receiver` methods connected via `card_phase_changed.connect`. Regression check passed. |
| 2 | OnCardEntersPhaseTriggerNodeType and OnCardLeavesPhaseTriggerNodeType are registered in automation_node_type_registry | VERIFIED | apps.py lines 139-140: both node types registered. Regression check passed. |
| 3 | Trigger services filter by pipe_id and support both specific phase targeting and wildcard (phase IS NULL) | VERIFIED | service_types.py lines 112-113: `Q(phase__isnull=True) \| Q(phase=to_phase)` filter confirmed. Regression check passed. |
| 4 | Recursion depth cap of 3 prevents infinite loops when an action triggers another transition | VERIFIED | service_types.py lines 92-96 (enters) and 137-142 (leaves): both `_signal_receiver` methods extract `_dispatch_depth = kwargs.get("_dispatch_depth", 0)` and pass it to `_handle_signal(dispatch_depth=...)`. Both `_handle_signal` methods assign `current_depth = dispatch_depth` (not hardcoded 0). Guard `if current_depth >= PIPE_AUTOMATION_MAX_RECURSION_DEPTH` is now functional. |
| 5 | PipeCardDataProviderType makes card context available as template variables in action nodes | VERIFIED | data_providers.py: class exists with get_data_chunk; apps.py line 155: registered in automation_data_provider_type_registry. Regression check passed. |
| 6 | SLALateTriggerNodeType fires exactly once when a card is first marked late — never re-fires for the same breach | VERIFIED | sla.py lines 199-228: run_sla_sweep collects `newly_late` list before bulk update, calls `dispatch_pipe_sla_automations(sla_status="late", ...)` for each. tasks.py lines 30-36: atomic `select_for_update` on PipeAutomationConfig with `late_fired` flag prevents re-fire. |
| 7 | SLAExpiredTriggerNodeType fires exactly once when a card is first marked expired — never re-fires for the same breach | VERIFIED | sla.py lines 157-195: run_sla_sweep collects `newly_expired` list before bulk update, calls `dispatch_pipe_sla_automations(sla_status="expired", ...)` for each. tasks.py lines 38-50: atomic check on `expired_fired` flag prevents re-fire. |
| 8 | If a card skips late and goes directly to expired, both triggers fire in sequence (late then expired) | VERIFIED | tasks.py lines 41-45: when `sla_status == "expired"` and `not config.late_fired`, the late service type fires first (`late_fired = True`), then the expired service type fires. Sequential firing logic is intact. |
| 9 | PipeAutomationConfig.late_fired resets to False when a card transitions phases — re-enabling the trigger for the new phase | VERIFIED | service.py lines 87-94: inside `transition_card()`, after `card.save()` and before `CardPhaseHistory.objects.create()`, calls `reset_pipe_automation_config_on_transition(card.id, card.pipe)`. tasks.py line 62: sets `late_fired=False` via `.update()`. Wrapped in `transaction.atomic()` so reset rolls back with any transition failure. |

**Score:** 9/9 truths verified

---

### Required Artifacts

#### Plan 05-01 Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/automation/service_types.py` | PipeCardEntersPhaseTriggerServiceType, PipeCardLeavesPhaseTriggerServiceType with functional recursion cap | VERIFIED | Both classes present. `_signal_receiver` reads `_dispatch_depth` from kwargs. `_handle_signal` accepts `dispatch_depth=0` and assigns to `current_depth`. No hardcoded 0. Recursion cap guard functional. |
| `backend/src/baserow/contrib/pipe/automation/node_types.py` | Trigger node types paired with service types | VERIFIED | OnCardEntersPhaseTriggerNodeType and OnCardLeavesPhaseTriggerNodeType defined and reference correct service types |
| `backend/src/baserow/contrib/pipe/automation/services/models.py` | Service models with pipe FK and nullable phase FK | VERIFIED | PipeCardEntersPhaseTriggerService and PipeCardLeavesPhaseTriggerService with correct FKs |
| `backend/src/baserow/contrib/pipe/automation/models.py` | Trigger node models extending AutomationTriggerNode | VERIFIED | OnCardEntersPhaseTriggerNode, OnCardLeavesPhaseTriggerNode exist with correct parent |
| `backend/src/baserow/contrib/pipe/automation/data_providers.py` | PipeCardDataProviderType for template variable resolution | VERIFIED | Class exists, get_data_chunk traverses path list through event_payload |

#### Plan 05-02 Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/automation/models.py` | PipeAutomationConfig join model with late_fired/expired_fired flags, SLA trigger node models | VERIFIED | PipeAutomationConfig with unique_together=(card_id, pipe), SLALateTriggerNode, SLAExpiredTriggerNode all present |
| `backend/src/baserow/contrib/pipe/automation/tasks.py` | dispatch_pipe_sla_automations callable from SLA sweep; reset_pipe_automation_config_on_transition callable from transition_card | VERIFIED | Both functions exist with correct logic. dispatch_pipe_sla_automations is now called from run_sla_sweep. reset_pipe_automation_config_on_transition is now called from transition_card. No longer orphaned. |
| `backend/src/baserow/contrib/pipe/automation/services/models.py` | SLALateTriggerService, SLAExpiredTriggerService models | VERIFIED | Both models with pipe FK present |
| `backend/src/baserow/contrib/pipe/automation/service_types.py` | SLALateTriggerServiceType, SLAExpiredTriggerServiceType | VERIFIED | Both present with dispatch_sla_event method |

#### Plan 05-03 Artifacts (Gap Closure)

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/automation/service_types.py` | Recursion depth read from signal kwargs instead of hardcoded 0 | VERIFIED | Lines 92 and 137: `kwargs.get("_dispatch_depth", 0)` pattern confirmed in both `_signal_receiver` methods |
| `backend/src/baserow/contrib/pipe/services/sla.py` | run_sla_sweep wired to dispatch_pipe_sla_automations for newly-late and newly-expired cards | VERIFIED | Lines 157-236: `newly_expired` and `newly_late` lists collected before bulk updates; `dispatch_pipe_sla_automations` called for each card in both loops |
| `backend/src/baserow/contrib/pipe/service.py` | transition_card calls reset_pipe_automation_config_on_transition | VERIFIED | Lines 87-94: call present inside `transaction.atomic()`, after `card.save()`, with import inside method body to avoid circular imports |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `automation/service_types.py` | `pipe/signals.py` | `card_phase_changed.connect in start_listening` | WIRED | Both PipeCardEntersPhaseTriggerServiceType and PipeCardLeavesPhaseTriggerServiceType connect to card_phase_changed at lines 84 and 130 |
| `pipe/apps.py` | `services/registries.py` | `service_type_registry.register BEFORE automation_node_type_registry.register` | WIRED | apps.py lines 120-125 register service types before lines 139-144 register node types — correct order preserved |
| `automation/node_types.py` | `automation/nodes/node_types.py` | `extends AutomationNodeTriggerType` | WIRED | All trigger node type classes extend AutomationNodeTriggerType |
| `automation/service_types.py` | `pipe/signals.py` | `_dispatch_depth passed through card_phase_changed signal kwargs and read back in _handle_signal` | WIRED | service.py line 114: `_dispatch_depth=_dispatch_depth` in signal send. service_types.py lines 92 and 137: `kwargs.get("_dispatch_depth", 0)` in both receivers |
| `automation/tasks.py` | `automation/models.py` | `select_for_update on PipeAutomationConfig for atomic once-only check-and-set` | WIRED | tasks.py line 26: `select_for_update().get_or_create()` — atomic once-only logic correct |
| `automation/service_types.py` | `automation/services/models.py` | `SLA service types dispatch to SLA trigger services` | WIRED | SLALateTriggerServiceType.dispatch_sla_event queries SLALateTriggerService.objects.filter(pipe=pipe) |
| `pipe/apps.py` | `services/registries.py` | `SLA service types registered BEFORE SLA node types` | WIRED | apps.py lines 124-125 register SLA service types before lines 143-144 register SLA node types |
| `automation/tasks.py` | `pipe/services/sla.py` | `dispatch_pipe_sla_automations called from run_sla_sweep` | WIRED | sla.py lines 173 and 215: `dispatch_pipe_sla_automations(...)` called inside `newly_expired` and `newly_late` loops |
| `pipe/service.py` | `automation/tasks.py` | `reset_pipe_automation_config_on_transition called from CardService.transition_card()` | WIRED | service.py lines 90-94: import and call present inside `transition_card()` after `card.save()` |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|---------|
| AUTO-01 | 05-01 | New trigger: "Card enters phase" fires when a card transitions into a specific phase | SATISFIED | PipeCardEntersPhaseTriggerServiceType connects to card_phase_changed, fires on to_phase match with wildcard support. Registration in apps.py confirmed. |
| AUTO-02 | 05-01 | New trigger: "Card leaves phase" fires when a card transitions out of a phase | SATISFIED | PipeCardLeavesPhaseTriggerServiceType connects to card_phase_changed, fires on from_phase match with wildcard support. Registration confirmed. |
| AUTO-03 | 05-01, 05-02, 05-03 | New trigger: "Card late" fires when a card's phase SLA is breached | SATISFIED | SLALateTriggerNodeType registered. run_sla_sweep now identifies newly-late cards and calls dispatch_pipe_sla_automations. Atomic once-only firing via PipeAutomationConfig.late_fired confirmed. |
| AUTO-04 | 05-02, 05-03 | New trigger: "Card expired" fires when a card's pipe SLA is breached | SATISFIED | SLAExpiredTriggerNodeType registered. run_sla_sweep now identifies newly-expired cards and calls dispatch_pipe_sla_automations. Atomic once-only firing via PipeAutomationConfig.expired_fired confirmed. |
| AUTO-05 | 05-01, 05-02 | Existing automation actions (email, Slack, HTTP, update fields) work with pipe card context | SATISFIED | PipeCardDataProviderType registered and provides card context. Recursion cap now functional — action nodes triggering phase transitions are bounded to depth 3. |

**Requirements Coverage:** 5/5 AUTO requirements SATISFIED. All marked complete in REQUIREMENTS.md.

---

### Anti-Patterns Found

None — no blockers or warnings found in the three modified files.

The three previously-identified blocker anti-patterns have been resolved:
- `current_depth = 0` hardcoded: removed. Both `_handle_signal` methods now read from `dispatch_depth` parameter.
- `dispatch_pipe_sla_automations` orphaned: resolved. Called from `run_sla_sweep` for both late and expired cards.
- `reset_pipe_automation_config_on_transition` orphaned: resolved. Called from `transition_card` after `card.save()`.

---

### Human Verification Required

None — all gaps were verifiable programmatically and have been confirmed closed.

---

### Re-verification Summary

All four gaps from the initial verification are confirmed closed:

**Gap 1 (Recursion depth cap): CLOSED**

Both `_signal_receiver` methods now extract `_dispatch_depth = kwargs.get("_dispatch_depth", 0)` from the signal kwargs and pass it to `_handle_signal` as `dispatch_depth`. Both `_handle_signal` methods assign `current_depth = dispatch_depth` (line 96 and 142). The guard `if current_depth >= PIPE_AUTOMATION_MAX_RECURSION_DEPTH` is now functional. `CardService.transition_card` accepts `_dispatch_depth=0` and passes it in `card_phase_changed.send()` at line 114.

**Gap 2 (SLA late trigger not wired): CLOSED**

`run_sla_sweep` now collects `newly_late` (cards with `sla_phase_deadline__lt=now` and `sla_status="on_time"`) as a list before the bulk update. For each card it calls `dispatch_pipe_sla_automations(sla_status="late", ...)`. Automation dispatch failures are caught with `except Exception` and logged, so SLA status updates are never blocked.

**Gap 3 (SLA expired trigger not wired): CLOSED**

`run_sla_sweep` now collects `newly_expired` (cards with `sla_pipe_deadline__lt=now` and `sla_status__in=["on_time", "late"]`) as a list before the bulk update. For each card it calls `dispatch_pipe_sla_automations(sla_status="expired", ...)`. Same defensive error handling applies.

**Gap 4 (late_fired never resets): CLOSED**

`transition_card` now calls `reset_pipe_automation_config_on_transition(card.id, card.pipe)` at lines 87-94, inside the `transaction.atomic()` block, after `card.save()` and before `CardPhaseHistory.objects.create()`. This resets `late_fired=False` via a targeted `.update()`, allowing the late SLA trigger to fire again in the new phase. `expired_fired` is intentionally not reset (pipe-level SLA is cumulative).

**Previously-passing items: no regressions**

Truths 1, 2, 3, and 5 from the initial verification all pass regression checks: signal connections, registration order, wildcard phase filter, and data provider registration are all unchanged and correct.

---

_Verified: 2026-02-26T15:30:00Z_
_Verifier: Claude (gsd-verifier)_
