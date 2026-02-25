# Roadmap: Baserow — Pipefy Clone Extension

## Overview

This milestone (v1.0 Core Workflow Engine) builds a Pipefy-style workflow engine as a new Pipe application type within Baserow. The build order is non-negotiable: new field types must be registered before anything references them; core models must exist before domain logic can operate on them; SLA governance and phase rules are built in parallel after models are stable; automations require legal transitions to exist; the Start Form depends on phase rules; and the Kanban view surfaces everything underneath it and comes last.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundation** - Register the contrib/pipe app skeleton and four new field types into Baserow's existing registries
- [ ] **Phase 2: Core Models** - Build Pipe, Phase, Card, audit trail, permissions, and export/import
- [ ] **Phase 3: SLA Governance** - Implement business-hours SLA calculation, Celery beat polling, and alert statuses
- [ ] **Phase 4: Phase Rules** - Add required-field transition gates and the PhaseRule registry
- [ ] **Phase 5: Automations** - Wire phase transition and SLA alert events to the existing automation engine
- [ ] **Phase 6: Start Form** - Build the pipe entry gate with public guest access
- [ ] **Phase 7: Kanban View** - Deliver the full pipe-aware kanban board with SLA badges and drag-drop enforcement

## Phase Details

### Phase 1: Foundation
**Goal**: The contrib/pipe app is installed and its new field types are fully registered — every downstream phase can reference currency, CPF, CNPJ, assignee, and connector fields without further work
**Depends on**: Nothing (first phase)
**Requirements**: FTYP-01, FTYP-02, FTYP-03, FTYP-04, FTYP-05, PIPE-01, PIPE-02, PIPE-03, PIPE-04, PIPE-07
**Success Criteria** (what must be TRUE):
  1. A user can create a Pipe application within a workspace and see it appear in the sidebar alongside other application types
  2. A user can configure a pipe's name, icon, and description and duplicate or delete it from the workspace
  3. A developer can add a currency field to a pipe and store BRL/USD/EUR values with correct locale formatting
  4. A developer can add a CPF or CNPJ field and the system rejects values that fail the algorithmic checksum
  5. A developer can add an assignee_select field and a connector field; all four new types pass the full existing field type test suite
**Plans**: TBD

Plans:
- [ ] 01-01: Scaffold contrib/pipe app — AppConfig, INSTALLED_APPS entry, PipeApplicationType skeleton in application_type_registry, initial migrations with pinned dependency heads
- [ ] 01-02: Implement CurrencyFieldType (django-money) and AssigneeSelectFieldType — register into field_type_registry, implement full FieldType interface, write test suite
- [ ] 01-03: Implement CPFFieldType, CNPJFieldType, and ConnectorFieldType — register into field_type_registry, validate-docbr integration, write test suite

### Phase 2: Core Models
**Goal**: Users can create, view, edit, move, and delete cards through phases — with a complete audit trail — and workspace exports include pipe data and permissions enforce pipe-scoped operations
**Depends on**: Phase 1
**Requirements**: PIPE-05, PIPE-06, CARD-01, CARD-02, CARD-03, CARD-04, CARD-05, CARD-06, CARD-07, CARD-08, CARD-09
**Success Criteria** (what must be TRUE):
  1. A user can create phases within a pipe, rename them, reorder them, and delete them
  2. A user can create a card in the first phase, open its detail view showing all field values and the current phase indicator, edit field values, and see the card's sequential number (#1, #2...)
  3. A user can move a card to a different phase (without rule enforcement yet) and the move is recorded in the immutable audit trail
  4. A user can soft-delete a card and restore it from trash; the audit trail entry for the deletion is preserved
  5. A user can add threaded comments on a card, and filter or sort cards within a phase
**Plans**: TBD

Plans:
- [ ] 02-01: Pipe and Phase models — Phase with OrderableMixin, phase-specific field visibility config, PhaseHandler CRUD, REST API, WebSocket signals
- [ ] 02-02: Card model — JSONField data storage, sequential card numbering, CardHandler CRUD, CardService.create_card() and transition_card() with select_for_update, Card REST API
- [ ] 02-03: CardPhaseHistory immutable audit model, card comments model, card filter/sort API, soft delete with trash integration
- [ ] 02-04: PipeObjectScopeType + PhaseObjectScopeType + CardObjectScopeType, operation types, enterprise default_roles.py entries, PipeApplicationType.export_serialized and import_serialized

### Phase 3: SLA Governance
**Goal**: The system automatically tracks whether cards are within their time limits and marks them late or expired — using business-hours-only calculation that correctly handles weekends, Brazilian public holidays, and DST transitions
**Depends on**: Phase 2
**Requirements**: SLA-01, SLA-02, SLA-03, SLA-04, SLA-05, SLA-06, SLA-07, SLA-08
**Success Criteria** (what must be TRUE):
  1. An admin can set a per-phase time limit and a per-pipe end-to-end time limit for a pipe
  2. An admin can configure a Work Calendar (business hours, working days, public holidays, timezone) for a pipe
  3. A card that exceeds its phase time limit is automatically marked "late" by the system; a card that exceeds the pipe time limit is marked "expired"
  4. SLA deadlines computed across weekend boundaries and DST transitions (America/Sao_Paulo) are correct to the minute
  5. Cards display yellow visual indicators when late and red indicators when expired, visible in card detail
**Plans**: TBD

Plans:
- [ ] 03-01: WorkCalendar model and BusinessHoursCalculator service — zoneinfo DST-safe arithmetic, holidays library BR integration, full unit test suite with DST edge cases
- [ ] 03-02: SLAPolicy model, SLAHandler — deadline initialization in CardService.create_card(), reset in CardService.transition_card(), SLA status on Card model
- [ ] 03-03: sla_check_celery_task with celery_singleton, optimistic UPDATE ... WHERE pattern, dedicated pipe_sla queue, SLA status REST API fields and visual indicator data

### Phase 4: Phase Rules
**Goal**: Cards cannot move to the next phase if required fields are empty — the system blocks the transition at the API level and shows clear validation errors to the user
**Depends on**: Phase 2
**Requirements**: RULE-01, RULE-02, RULE-03, RULE-04
**Success Criteria** (what must be TRUE):
  1. An admin can define which fields are required before a card can exit a phase
  2. When a user attempts to move a card with missing required fields, the API returns a validation error and the card does not move
  3. The user sees a clear, actionable error message identifying which specific fields must be filled
  4. An admin can configure conditional field visibility rules based on the card's current phase
**Plans**: TBD

Plans:
- [ ] 04-01: PhaseRule model with PolymorphicContentTypeMixin, phase_rule_type_registry, RequiredFieldRuleType, PhaseRuleHandler.validate_exit_rules() and validate_entry_rules()
- [ ] 04-02: Wire PhaseRuleHandler into CardService.transition_card() (inside the existing select_for_update transaction), conditional field visibility config REST API

### Phase 5: Automations
**Goal**: The automation engine fires when cards enter or leave phases and when SLA thresholds are breached — using first-class trigger nodes that cannot create infinite loops
**Depends on**: Phase 4
**Requirements**: AUTO-01, AUTO-02, AUTO-03, AUTO-04, AUTO-05
**Success Criteria** (what must be TRUE):
  1. An admin can configure an automation that runs when a card enters a specific phase; the trigger fires exactly once per transition
  2. An admin can configure an automation that runs when a card leaves a specific phase; the trigger fires exactly once per transition
  3. An admin can configure an automation that fires when a card is marked late or expired; these triggers fire from the SLA Celery task
  4. Existing automation actions (send email, post to Slack, HTTP webhook, update fields) work correctly with pipe card context
  5. An automation that updates a card field during a phase-transition trigger does not cause the trigger to fire again
**Plans**: TBD

Plans:
- [ ] 05-01: OnCardEntersPhaseTriggerNode and OnCardLeavePhaseTriggerNode — first-class trigger types in automation registry, signal-based integration (pipe emits card_phase_changed, automation consumes), recursion depth cap
- [ ] 05-02: SLABreachedTriggerNode (card.late, card.expired), dispatch_pipe_automations Celery task, PipeAutomationConfig join model, pipe card context payload for existing action nodes

### Phase 6: Start Form
**Goal**: Users and external guests can submit a Start Form to create a card in the first phase of a pipe — the form captures initial required data and the card enters phase rules validation immediately
**Depends on**: Phase 4
**Requirements**: FORM-01, FORM-02, FORM-03, FORM-04
**Success Criteria** (what must be TRUE):
  1. An admin can configure a Start Form for a pipe by selecting which fields appear on the form
  2. A logged-in user can fill the Start Form and a card is created in the first phase with the submitted field values
  3. An admin can generate a public shareable link for the Start Form that works without a Baserow account
  4. A guest user who submits the Start Form via the public link sees a confirmation and a card is created in the first phase automatically
**Plans**: TBD

Plans:
- [ ] 06-01: StartForm model (pipe-bound, locked to Phase 1), StartForm REST API, admin configuration UI for field selection
- [ ] 06-02: Public guest access mode — shareable link generation, unauthenticated form submission endpoint, card creation in Phase 1 via CardService, submission confirmation UX

### Phase 7: Kanban View
**Goal**: Users see all phases as columns with cards in each, can drag cards between phases (with rule enforcement), and see SLA status at a glance — the complete workflow experience is visible in one view
**Depends on**: Phase 5, Phase 6
**Requirements**: VIEW-01, VIEW-02, VIEW-03, VIEW-04, VIEW-05
**Success Criteria** (what must be TRUE):
  1. A user sees a kanban board with one column per phase showing cards in each phase; the board reflects real-time updates
  2. A user can drag a card from one phase column to another and the transition succeeds only if phase rules are satisfied — a clear error appears if not
  3. Cards on the kanban board display a yellow indicator when late and a red indicator when expired without requiring the user to open the card
  4. A user can hover or click a card to see a preview with key field values, the current assignee, and comment count
  5. A user can apply filters and sorting to the kanban view and the board updates to show only matching cards
**Plans**: TBD

Plans:
- [ ] 07-01: PipeKanbanViewType backend — annotated queryset with select_related/prefetch_related, composite index (sla_deadline, sla_status, current_phase_id), per-phase pagination API (max 50 cards/column)
- [ ] 07-02: Frontend PipeKanbanBoard.vue, PhaseColumn.vue — vue-draggable-plus drag-drop, rule gate enforcement on drop, real-time WebSocket column updates
- [ ] 07-03: CardItem.vue with SLABadge.vue (color-coded), CardModal.vue with full card detail + activity feed + comments, kanban filter/sort UI

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7

Note: Phase 3 (SLA Governance) and Phase 4 (Phase Rules) both depend only on Phase 2 and can be planned in parallel, but must both complete before Phase 5.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 0/3 | Not started | - |
| 2. Core Models | 0/4 | Not started | - |
| 3. SLA Governance | 0/3 | Not started | - |
| 4. Phase Rules | 0/2 | Not started | - |
| 5. Automations | 0/2 | Not started | - |
| 6. Start Form | 0/2 | Not started | - |
| 7. Kanban View | 0/3 | Not started | - |
