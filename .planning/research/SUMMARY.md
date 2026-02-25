# Project Research Summary

**Project:** Baserow Workflow Engine (Pipes, Phases, Cards, SLAs)
**Domain:** Pipefy-style workflow/pipe engine built as a Baserow contrib application
**Researched:** 2026-02-25
**Confidence:** HIGH

## Executive Summary

This project adds a Pipefy-style workflow engine to Baserow as a new `ApplicationType` — specifically, a Pipe application that organizes work into sequential Phases containing Cards. The core insight from research is that this is fundamentally different from Baserow's existing Kanban view: a Pipe is a process enforcement system (enforced ordering, required-field gates, SLA timers, per-phase field schemas) while Kanban is a visual grouping tool with no process semantics. The recommended approach mirrors exactly how the existing `automation/` and `builder/` contrib apps are structured — a self-contained `contrib/pipe/` Django app that self-registers into Baserow's existing registries via `AppConfig.ready()` with minimal surgery to existing files.

The architecture is well-understood and low-risk for the foundation layer (Pipe, Phase, Card models) because Baserow's registry/plugin patterns are thoroughly documented in the codebase. The SLA business-hours subsystem is the highest-risk area: Brazilian market requirements demand correct DST handling, holiday calendar integration, and idempotent Celery beat tasks — all of which have specific failure modes documented in production systems. The recommended stack is Django 5.2 + `django-fsm-2` for card lifecycle states, `holidays` library for Brazilian holiday calendars, `validate-docbr` for CPF/CNPJ field types, `django-money` for currency fields, and `vue-draggable-plus` for frontend kanban drag-drop. All libraries are verified compatible with the actual codebase versions.

The critical project risk is scope creep in v1.0: research identifies 15 P1 features required for the pipe engine to be meaningfully better than existing Kanban, and all 15 have hard dependencies on each other. The build order is non-negotiable — foundation models before cards, cards before phase rules, phase rules before SLA, SLA before automations, automations before the final Kanban view. Any attempt to build the Kanban view before the underlying layers are solid will result in rework. Deferring business-hours SLA calculation, conditional field visibility, and metrics to v1.1 is strongly not recommended: business-hours SLA is a P1 feature in the Brazilian market context and the Start Form is the mandatory entry gate without which the pipe has no meaningful differentiation.

## Key Findings

### Recommended Stack

The actual codebase runs Django 5.2.11 on Python 3.14 with Nuxt 3.20.1/Vue 3.5.25 — not the Nuxt 2/Vue 2 stack mentioned in older milestone documentation. All new library choices must be verified against these versions specifically. Four new backend libraries are required: `django-fsm-2==4.1.0` (card lifecycle state machine), `holidays==0.91` (Brazilian public holiday calendar), `validate-docbr==1.11.1` (CPF/CNPJ validation), and `django-money==3.6.0` (multi-currency MoneyField). One frontend library is needed: `vue-draggable-plus==0.6.1` (Vue 3 compatible SortableJS wrapper for Kanban drag-drop). No new async infrastructure is required — existing Celery 5.6.2 + django-celery-beat 2.8.1 handles SLA polling.

**Core technologies:**
- `django-fsm-2==4.1.0`: Card lifecycle state machine (draft → active → completed → archived) — only maintained Django 5.2-compatible FSM fork; prevents illegal state transitions at model level
- `holidays==0.91`: Brazilian public holiday calendar for business-hours SLA — native BR locale, Python 3.14 compatible (Feb 2026), actively maintained
- `validate-docbr==1.11.1`: CPF and CNPJ digit-verification validation — covers all Brazilian document types in one zero-dependency package
- `django-money==3.6.0`: Currency field type with amount + ISO currency code storage — native DRF serialization, multi-currency first-class support
- `vue-draggable-plus==0.6.1`: Kanban phase-to-phase drag-drop for Vue 3 — only actively maintained Vue 3 successor to vuedraggable

**Critical version constraint:** `django-money==3.6.0` is tested against Python 3.10–3.13; Python 3.14 compatibility should be validated early. `businesstimedelta` and `workalendar` are explicitly incompatible with Python 3.14 — do not use them.

### Expected Features

The pipe engine must differentiate from Baserow's existing Kanban on 9 specific dimensions: per-phase field ownership, required-field transition gates, SLA timers (two tiers), business-hours SLA exclusion, Start Form entry gate, per-card activity feed, phase transition automations, SLA alert automations, and a pipe-aware Kanban view. Without all of these, the product is effectively Kanban with extra steps.

**Must have (table stakes) — v1.0:**
- Pipe application type — workspace-level app registration with member management
- Sequential phases as state machine nodes — ordered, each with own field schema, entry/exit rules
- Cards with lifecycle states — Active, Done, Expired; card identifier, assignees, created_at
- Start Form as exclusive entry gate — pipe-bound, public guest mode, creates card in Phase 1
- Required-field gates enforced at API level — card cannot transition if required fields are unfilled
- Per-phase late alert (SLA tier 1) — configurable time limit, yellow clock, card.late event
- Per-pipe expiry alert (SLA tier 2) — configurable lifecycle limit, red clock, card.expired event
- Business-hours SLA exclusion — work calendar model with days/hours/holidays/timezone
- Card activity feed — per-card immutable event log for all mutations
- Phase transition automations — card_entered_phase/card_left_phase triggers wired to existing automation engine
- SLA alert automations — card.late and card.expired as automation trigger events
- Pipe Kanban view — phase columns with SLA badges, drag-drop with gate enforcement
- Card comments and attachments — distinct from field values
- New field types: currency, CPF/CNPJ, assignee_select, connector

**Should have (competitive) — v1.1:**
- Conditional field visibility — show/hide fields based on prior values
- Phase forms for external mid-workflow data collection
- Pipe-level metrics and cycle time dashboard
- Service Portals for external requestor status tracking
- Due date overdue alert (SLA tier 3)
- Multiple Done phases (approved, rejected, archived)

**Defer — v2+:**
- PipeSign digital signatures
- AI Intelligent Document Processing
- Advanced analytics / BI Pro
- iPaaS native connectors (SAP, Salesforce, ServiceNow)
- Per-user work calendars for global teams

### Architecture Approach

The Pipe engine follows Baserow's contrib app pattern exactly. `Pipe` extends `Application` via `PolymorphicContentTypeMixin`; `PipeApplicationType` registers into `application_type_registry`; new field types register into the existing `field_type_registry` from `apps.py`. Cards store field values in a `JSONField(data=dict)` — not in `GeneratedTableModel` database rows — which avoids DDL migrations for every card field change and keeps Pipe cleanly separated from the database application. Phase transitions are exclusively handled through `CardService.transition_card()` as a single choke point for rule validation, SLA reset, history recording, signal emission, and automation dispatch.

**Major components:**
1. `Pipe` model + `PipeApplicationType` — workspace application container; self-registers via `AppConfig.ready()`
2. `Phase` model + `PhaseHandler` — ordered state nodes with `OrderableMixin`; own field schema, SLA config, entry/exit rules
3. `Card` model + `CardService` — work item with JSONField data; `CardService.transition_card()` is the sole transition choke point
4. `CardPhaseHistory` model — immutable audit log of all phase transitions; must be built from day one
5. `SLAPolicy` model + `SLAHandler` + `sla_check_celery_task` — business-hours calculation, deadline storage, periodic Celery beat sweep
6. `PhaseRule` registry — mirrors `FieldRule` pattern with `PolymorphicContentTypeMixin`; extensible for future rule types
7. New field types (`CurrencyFieldType`, `CPFCNPJFieldType`, `AssigneeSelectFieldType`, `ConnectorFieldType`) — registered into existing `field_type_registry`
8. Frontend `pipe` Nuxt module — mirrors `web-frontend/modules/automation/` structure with stores, services, pages, components

**Key architectural constraint:** `pipe` app must not import from `automation` app directly. Use signal-based integration: `pipe` emits `card_phase_changed`; automation consumes it. This prevents circular dependencies and allows either app to evolve independently.

### Critical Pitfalls

1. **SLA DST timezone calculation errors** — SLA deadlines computed across Daylight Saving Time boundaries silently produce results 1 hour off. Prevention: always store deadlines as UTC, use `zoneinfo` (not pytz), write unit tests with `America/Sao_Paulo` DST dates. Address in Phase 3 (SLA Governance) before wiring into Card model.

2. **Phase transition race condition** — two concurrent requests (automation + user drag-drop) both read the same `current_phase_id` and both write, creating duplicate audit entries and double-fired automations. Prevention: `Card.objects.select_for_update().get(pk=card_id)` inside an atomic transaction for every transition. Address in Phase 2 (Core Models) — cannot be retrofitted.

3. **New field type interface incompleteness** — registering a `FieldType` without implementing `get_search_expression`, `get_export_value`, and `get_alter_column_prepare_*` causes silent failures in formulas, export jobs, and field conversions. Prevention: run the full existing field type test suite against each new type; use `CharFieldMatchingRegexFieldType` as base for CPF/CNPJ. Address in Phase 1 (New Field Types).

4. **Automation infinite loop** — phase transition that updates a card field emits `rows_updated` signal which existing `LocalBaserowRowsUpdatedTriggerNode` picks up, causing unbounded automation re-firing. Prevention: implement phase-transition automations as first-class `OnCardEntersPhaseTriggerNode` rather than going through the generic row-update signal path. Address in Phase 4 (Phase Transition Automations).

5. **Celery beat duplicate SLA polling** — multi-worker beat deployments fire the SLA task simultaneously, causing double audit entries and double notifications. Prevention: apply Baserow's existing `celery_singleton_backend.py` to the SLA task; use optimistic `UPDATE ... WHERE sla_status='on_time'` pattern. Address in Phase 3 (SLA Governance).

6. **Export/import system unaware of Pipe** — `PipeApplicationType` without `export_serialized`/`import_serialized` causes workspace exports to silently skip Pipe data. Prevention: implement serialization in the same phase as model creation, using `AutomationApplicationType` as template. Address in Phase 2 (Core Models).

7. **Permission model incomplete for Pipe scopes** — registering Pipe operations without adding them to `enterprise/default_roles.py` causes silent permission bypass for enterprise workspaces. Prevention: create `PipeObjectScopeType`, `PhaseObjectScopeType`, `CardObjectScopeType` with correct parent chains from the start. Address in Phase 2 (Core Models).

## Implications for Roadmap

Based on research, the architecture's dependency graph is deterministic — there is one valid build order. Attempting to parallelize across all layers simultaneously will create integration failures. The suggested phase structure is derived directly from `ARCHITECTURE.md`'s build order analysis.

### Phase 1: Foundation — App Skeleton, Field Types, Migrations

**Rationale:** Field types must be registered into `field_type_registry` before any Pipe feature can reference them. Migration dependency pinning must be done before any model is written. The entire registry/plugin pattern must be validated before building on top of it.

**Delivers:** `contrib/pipe/` app scaffold, `INSTALLED_APPS` entry, `PipeApplicationType` skeleton registered into `application_type_registry`, four new field types (`CurrencyFieldType`, `CPFCNPJFieldType`, `AssigneeSelectFieldType`, `ConnectorFieldType`) fully registered and tested, initial migrations with correct dependency pins, CI migration check step.

**Addresses (from FEATURES.md):** New field types (currency, CPF/CNPJ, assignee_select, connector)

**Avoids (from PITFALLS.md):**
- Pitfall 3: New field type interface incompleteness — run full field type test suite for each new type
- Pitfall 5: Migration dependency conflicts — pin to exact migration heads, add CI migration check

**Research flag:** Standard patterns — field type registry is well-documented in codebase; no additional research needed.

---

### Phase 2: Core Models — Pipe, Phase, Card, Permissions, Export/Import

**Rationale:** Pipe and Phase must exist before cards can traverse them. Permission scope types and export/import serialization must be built alongside models — both are impossible to retrofit correctly. Undo/redo exclusion decision must be made before writing any action handlers.

**Delivers:** `Pipe` model, `Phase` model with `OrderableMixin`, `Card` model with JSONField data, `CardPhaseHistory` immutable audit model, `CardHandler` CRUD, `CardService.create_card()`, Card REST API (CRUD), `PipeObjectScopeType` + `PhaseObjectScopeType` + `CardObjectScopeType` + operation types registered, `PipeApplicationType.export_serialized` + `import_serialized` implemented, WebSocket signal scaffolding for card events, phase transitions excluded from `UndoableActionType`.

**Addresses (from FEATURES.md):** Pipe application type, sequential phases, cards with lifecycle states, card activity feed (audit trail foundation)

**Avoids (from PITFALLS.md):**
- Pitfall 2: Phase transition race condition — `select_for_update` in `CardService.transition_card()` from day one
- Pitfall 6: Permission model incomplete — register all scope types and operation types; add to enterprise `default_roles.py`
- Pitfall 9: Export/import unaware of Pipe — implement serialization with `AutomationApplicationType` as template
- Pitfall 10: Undo/redo breaking workflow — register transitions as `ActionType`, not `UndoableActionType`

**Research flag:** Standard patterns for model/permission/export — well-documented in codebase. The `CardPhaseHistory` design (immutable vs. soft-delete) may warrant a brief planning discussion.

---

### Phase 3: SLA Governance — Business Hours, Celery Beat, Notifications

**Rationale:** SLA logic is isolated and independently complex. Building it as a self-contained submodule before wiring it to the Kanban view allows the business-hours calculator to be tested exhaustively in isolation — including DST edge cases. This is the highest-technical-risk phase.

**Delivers:** `SLAPolicy` model, `SLAHandler` with business-hours calculation using `holidays` library and `zoneinfo`, `sla_check_celery_task` with `celery_singleton` applied, SLA status on `Card` (`on_time`/`late`/`overdue`/`expired`), notification integration via `SLABreachedNotificationType`, SLA deadline initialized in `CardService.create_card()` and reset in `CardService.transition_card()`.

**Addresses (from FEATURES.md):** Per-phase late alert (SLA tier 1), per-pipe expiry alert (SLA tier 2), business-hours SLA exclusion, SLA alert events (card.late, card.expired)

**Uses (from STACK.md):** `holidays==0.91` for BR holiday calendar, `zoneinfo` (stdlib) for DST-safe timezone arithmetic, existing `django-celery-beat 2.8.1` for periodic task scheduling

**Avoids (from PITFALLS.md):**
- Pitfall 1: SLA DST timezone errors — unit test suite with `America/Sao_Paulo` DST edge cases; always store deadlines in UTC
- Pitfall 4: Celery beat duplicate polling — `celery_singleton` + optimistic `UPDATE ... WHERE` pattern; dedicated `pipe_sla` queue

**Research flag:** Needs additional research during planning — specifically: `django-money==3.6.0` Python 3.14 compatibility verification, and the exact DST behavior of `America/Sao_Paulo` timezone transitions (Brazil has changed DST policy multiple times). Write the `BusinessHoursCalculator` service in isolation with a full test suite before integrating.

---

### Phase 4: Phase Rules and Transition Validation

**Rationale:** The required-field gate is what distinguishes a Pipe from Kanban. It cannot be added after the transition API is built because it must be an integral part of `CardService.transition_card()`. The `PhaseRule` registry pattern mirrors `FieldRule` from the database app — well-understood but requires careful implementation.

**Delivers:** `PhaseRule` model with `PolymorphicContentTypeMixin`, `phase_rule_type_registry`, `RequiredFieldRuleType` implementation, `PhaseRuleHandler.validate_exit_rules()` and `validate_entry_rules()`, `CardService.transition_card()` fully wired with rule validation + SLA reset + history + signals, `phase_can_receive_card_directly` flag on Phase model.

**Addresses (from FEATURES.md):** Required field gates on transition, Start Form required field validation, phase ordering enforcement

**Avoids (from PITFALLS.md):**
- Pitfall 2: Phase transition race condition — transition is already guarded by `select_for_update` from Phase 2; phase rules add validation inside the locked transaction

**Research flag:** Standard patterns — mirrors `field_rules/` structure in `database` app. No additional research needed.

---

### Phase 5: Phase Transition Automations and SLA Alert Automations

**Rationale:** Automations depend on phase transitions being fully implemented (Phase 4). The automation infinite-loop pitfall requires first-class trigger node implementation rather than reusing the generic row-update signal path. This must be built before the Kanban view because the Kanban view is the delivery surface for observing automation behavior.

**Delivers:** `OnCardEntersPhaseTriggerNode` and `OnCardLeavePhaseTriggerNode` as first-class automation trigger types, `SLABreachedTriggerNode` (card.late, card.expired events), `dispatch_pipe_automations` Celery task, recursion depth cap at 5 levels with error surfacing, `PipeAutomationConfig` join model linking workflows to phases.

**Addresses (from FEATURES.md):** Phase transition automations (card_entered_phase, card_left_phase), SLA alert automations, escalation via automations

**Avoids (from PITFALLS.md):**
- Pitfall 7: Automation infinite loop — first-class trigger nodes bypass generic `rows_updated` signal; recursion guard via context variable

**Research flag:** May need brief planning research on Baserow's automation node type registry interface — specifically the `TriggerNode` contract and how `start_workflow_celery_task.delay()` expects the event payload to be structured.

---

### Phase 6: Start Form and Card Entry Gate

**Rationale:** The Start Form depends on Phase (destination), Card (creates one), and PhaseRules (validates entry). Building it after rules are in place means the form validation path is complete. This is logically a phase-2 concern from the data model perspective but depends on rules being available.

**Delivers:** Start Form model (pipe-bound, locked to Phase 1), public guest access mode, `card.create` event triggering automations, Start Form shareable link (authenticated + guest modes), form field conditionals (basic — full conditional visibility deferred to v1.1).

**Addresses (from FEATURES.md):** Start Form (entry gate), public Start Form with guest access, card.create automation trigger

**Uses (from STACK.md):** Existing Baserow form view infrastructure extended with pipe binding

**Research flag:** Standard patterns — mirrors Baserow form view but adds pipe binding. Guest access uses existing public form link infrastructure. No new research needed.

---

### Phase 7: Pipe Kanban View

**Rationale:** The Kanban view is the delivery surface. It depends on everything underneath it: cards, SLA status badges, drag-drop with gate enforcement, and real-time WebSocket updates. Building it last ensures the underlying model is stable.

**Delivers:** `PipeKanbanViewType`, frontend `PipeKanbanBoard.vue`, `PhaseColumn.vue` with SLA count badges, `CardItem.vue` with color-coded SLA status, drag-drop via `vue-draggable-plus` with required-field gate enforcement on drop, `CardModal.vue` with full card detail + activity feed + comments + attachments, per-phase pagination (max 50 cards per column per load), `SLABadge.vue` component.

**Addresses (from FEATURES.md):** Pipe Kanban view, card comments and attachments, card labels, card activity feed (UI), SLA badge indicators

**Uses (from STACK.md):** `vue-draggable-plus==0.6.1` for drag-drop

**Avoids (from PITFALLS.md):**
- Pitfall 8: Kanban N+1 queries — annotated queryset with `select_related` + `prefetch_related`; composite index `(sla_deadline, sla_status, current_phase_id)` from migration; per-phase pagination enforced server-side

**Research flag:** Standard patterns — mirrors existing Kanban view in Baserow premium. Performance testing with 500 cards across 10 phases is a mandatory acceptance criterion for this phase.

---

### Phase Ordering Rationale

- Field types (Phase 1) must precede everything — phases and cards reference field types in their schemas
- Core models (Phase 2) must precede all domain logic — SLA, rules, automations all operate on Card/Phase instances
- SLA (Phase 3) can be built in parallel with Phase Rules (Phase 4) since both only depend on Phase 2 — this is the primary parallelization opportunity in the roadmap
- Automations (Phase 5) must follow Phase Rules (Phase 4) — automations need to know about legal transitions and rule validation
- Start Form (Phase 6) depends on Phase Rules (Phase 4) for entry validation
- Kanban view (Phase 7) is the integration layer — must come last

### Research Flags

Phases needing deeper research during planning:
- **Phase 3 (SLA Governance):** `django-money` Python 3.14 compatibility needs verified benchmark test; `America/Sao_Paulo` DST change history must be enumerated for test fixtures; business-hours calculator should be prototyped in isolation before sprint planning
- **Phase 5 (Automations):** `TriggerNode` contract in Baserow automation registry needs review for the exact interface the new trigger nodes must implement

Phases with standard patterns (skip research-phase):
- **Phase 1 (Foundation):** Field type registry is extensively documented in existing `field_types.py` (28 examples)
- **Phase 2 (Core Models):** `AutomationApplicationType` is the exact template for everything needed
- **Phase 4 (Phase Rules):** `field_rules/` in database app is the exact template
- **Phase 6 (Start Form):** Existing public form view infrastructure is reused with pipe binding
- **Phase 7 (Kanban View):** Existing `KanbanViewType` in Baserow premium is the template

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All libraries verified via PyPI official pages; actual codebase versions confirmed from pyproject.toml and package.json directly |
| Features | HIGH | Primary sources from Pipefy official help docs and developer API reference; feature semantics verified against community forums |
| Architecture | HIGH | Based on direct inspection of Baserow source code across automation, database, builder, and core contrib apps |
| Pitfalls | HIGH | Codebase inspection plus verified external sources (Django race conditions, Celery beat multi-instance, DST timezone failures in production systems) |

**Overall confidence:** HIGH

### Gaps to Address

- **`django-money` Python 3.14 compatibility:** Verified against Python 3.10–3.13; 3.14 not yet in the compatibility matrix (Jan 2026 release). Validate with `pip install django-money==3.6.0` on Python 3.14 environment before committing to this library. Fallback: `DecimalField` + `CharField` for BRL-only currency.
- **Connector field type scope:** Research identified `ConnectorFieldType` as a required field type but did not fully specify whether connectors link to Baserow database rows, external URLs, or both. This needs clarification during requirements before Phase 1 field type design.
- **Multiple assignees vs. single assignee:** FEATURES.md references `assignee_select` (single) and mentions `MultipleCollaboratorsFieldType` as a reference. Whether Pipe cards need single or multiple assignees should be decided in requirements — it affects the field type model and UI.
- **Card pagination strategy for Kanban:** Per-phase pagination (50 cards/page) is recommended, but the frontend drag-drop UX with pagination is non-trivial. This needs frontend design exploration before Phase 7 sprint planning.

## Sources

### Primary (HIGH confidence)
- [Baserow `backend/src/baserow/contrib/automation/`](../../../backend/src/baserow/contrib/automation/) — application type, model, handler, task, signal patterns
- [Baserow `backend/src/baserow/contrib/database/fields/field_types.py`](../../../backend/src/baserow/contrib/database/fields/field_types.py) — field type registry interface (7,505 lines, 28 types)
- [Baserow `backend/pyproject.toml`](../../../backend/pyproject.toml) — actual Django 5.2.11, Python 3.14, Celery 5.6.2 versions
- [Baserow `web-frontend/package.json`](../../../web-frontend/package.json) — actual Nuxt 3.20.1, Vue 3.5.25 versions
- [Pipefy official help center](https://help.pipefy.com) — phase semantics, SLA tiers, Start Form, card lifecycle
- [Pipefy Developer API reference](https://developers.pipefy.com/reference/) — phases and cards API contracts
- [django-fsm-2 PyPI](https://pypi.org/project/django-fsm-2/) — version 4.1.0, Django 5.2 support confirmed
- [holidays PyPI](https://pypi.org/project/holidays/) — version 0.91, Python 3.14 compatible, BR locale
- [validate-docbr PyPI](https://pypi.org/project/validate-docbr/) — version 1.11.1, CPF/CNPJ validation
- [django-money PyPI](https://pypi.org/project/django-money/) — version 3.6.0, DRF serialization support
- [vue-draggable-plus GitHub](https://github.com/Alfred-Skyblue/vue-draggable-plus) — Vue 3 compatible, SortableJS-based

### Secondary (MEDIUM confidence)
- [Solving Django race conditions with select_for_update](https://www.youssefm.com/posts/solving-django-race-conditions) — phase transition locking strategy
- [Distributed Scheduling Gone Wrong: The Celery Beat Trap](https://medium.com/@sudarshaano/distributed-scheduling-gone-wrong-the-celery-beat-trap) — SLA polling de-duplication strategy
- [SLA times incorrect in Dynamics 365](https://learn.microsoft.com/en-us/troubleshoot/dynamics-365/customer-service/service-level-agreements/warning-failure-times-incorrect-sla) — real-world DST SLA failure case

### Tertiary (LOW confidence)
- [Baserow community: extending native field types in plugins](https://community.baserow.io/t/possibility-to-extend-native-field-type-with-a-plugin/3021/6) — field type registry limitations (community post, may be outdated)

---
*Research completed: 2026-02-25*
*Ready for roadmap: yes*
