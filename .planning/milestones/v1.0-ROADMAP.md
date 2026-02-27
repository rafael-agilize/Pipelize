# Roadmap: Baserow — Pipefy Clone Extension

## Overview

This milestone (v1.0 Core Workflow Engine) builds a Pipefy-style workflow engine as a new Pipe application type within Baserow. The build order is non-negotiable: new field types must be registered before anything references them; core models must exist before domain logic can operate on them; SLA governance and phase rules are built in parallel after models are stable; automations require legal transitions to exist; the Start Form depends on phase rules; and the Kanban view surfaces everything underneath it and comes last.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation** - Register the contrib/pipe app skeleton and four new field types into Baserow's existing registries
- [x] **Phase 2: Core Models** - Build Pipe, Phase, Card, audit trail, permissions, and export/import (completed 2026-02-25)
- [x] **Phase 3: SLA Governance** - Implement business-hours SLA calculation, Celery beat polling, and alert statuses (completed 2026-02-26)
- [ ] **Phase 4: Phase Rules** - Add required-field transition gates and the PhaseRule registry
- [x] **Phase 5: Automations** - Wire phase transition and SLA alert events to the existing automation engine (completed 2026-02-26)
- [x] **Phase 6: Start Form** - Build the pipe entry gate with public guest access (completed 2026-02-26)
- [x] **Phase 7: Kanban View** - Deliver the full pipe-aware kanban board with SLA badges and drag-drop enforcement (completed 2026-02-26)
- [x] **Phase 8: Wire SLA Lifecycle** - Connect SLA deadline initialization, reset, and freeze to card creation and transition code paths (Gap Closure) (completed 2026-02-26)
- [x] **Phase 9: Fix Rule Modal & Search** - Fix frontend/backend key mismatch in rule violation modal and broken kanban search (Gap Closure) (completed 2026-02-27)
- [x] **Phase 10: Fix Celery SLA Queue** - Add pipe_sla to Celery worker queue so SLA sweep runs automatically (Gap Closure) (completed 2026-02-27)
- [x] **Phase 11: WebSocket Event Handlers** - Add frontend handlers for 6 missing WebSocket event types (Gap Closure) (completed 2026-02-27)
- [x] **Phase 12: Admin Configuration UI** - Build frontend UI for WorkCalendar, SLAPolicy, StartForm, and PhaseRule config (Gap Closure) (completed 2026-02-27)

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
- [x] 01-01-PLAN.md — Scaffold contrib/pipe app package and register PipeApplicationType (backend + frontend)
- [x] 01-02-PLAN.md — TDD: CurrencyFieldType + AssigneeSelectFieldType (DecimalField, workspace-scoped user picker)
- [x] 01-03-PLAN.md — TDD: CPFFieldType + CNPJFieldType + ConnectorFieldType (pure Python validation, cross-app linking)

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
**Plans**: 4 plans in 3 waves

Plans:
- [ ] 02-01-PLAN.md — Phase model (OrderableMixin), PhaseHandler CRUD, Phase REST API, WebSocket signals, default phases (Wave 1)
- [ ] 02-02-PLAN.md — Card + CardPhaseHistory models, CardHandler CRUD with sequential numbering, CardService.transition_card() with select_for_update, Card REST API (Wave 2)
- [ ] 02-03-PLAN.md — CardComment model, card comments API, card filter/sort, soft-delete with trash integration (Wave 3)
- [ ] 02-04-PLAN.md — PhaseObjectScopeType + CardObjectScopeType, operation types, enterprise default_roles.py, export/import serialization (Wave 3)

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
**Plans**: 3 plans in 3 waves

Plans:
- [ ] 03-01-PLAN.md — TDD: WorkCalendar model + BusinessHoursCalculator service (holidays==0.91 BR integration, zoneinfo DST-safe arithmetic, 16+ edge case tests) (Wave 1)
- [ ] 03-02-PLAN.md — TDD: SLAPolicy model + CardSLAMixin + SLAHandler (deadline init on card creation, reset on phase transition, freeze at terminal, bulk sweep) (Wave 2)
- [ ] 03-03-PLAN.md — sla_check_task Celery singleton on pipe_sla queue, SLA settings REST API (WorkCalendar + SLAPolicy CRUD), card detail SLA status fields + indicator colors (Wave 3)

### Phase 4: Phase Rules
**Goal**: Cards cannot move to the next phase if required fields are empty — the system blocks the transition at the API level and shows clear validation errors to the user
**Depends on**: Phase 2
**Requirements**: RULE-01, RULE-02, RULE-03, RULE-04
**Success Criteria** (what must be TRUE):
  1. An admin can define which fields are required before a card can exit a phase
  2. When a user attempts to move a card with missing required fields, the API returns a validation error and the card does not move
  3. The user sees a clear, actionable error message identifying which specific fields must be filled
  4. An admin can configure conditional field visibility rules based on the card's current phase
**Plans**: 2 plans in 2 waves

Plans:
- [ ] 04-01-PLAN.md — PhaseRule polymorphic model + phase_rule_type_registry + RequiredFieldRuleType + PhaseRuleHandler + Phase Rule CRUD REST API (Wave 1)
- [ ] 04-02-PLAN.md — Wire PhaseRuleHandler into CardService.transition_card() with skip-phase enforcement, conditional field visibility PATCH endpoint + card detail filtering (Wave 2)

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
**Plans**: 2 plans in 2 waves

Plans:
- [ ] 05-01-PLAN.md — Phase transition triggers: OnCardEntersPhaseTriggerNodeType + OnCardLeavesPhaseTriggerNodeType, signal-based dispatch from card_phase_changed, recursion depth cap, PipeCardDataProviderType (Wave 1)
- [ ] 05-02-PLAN.md — SLA triggers: SLALateTriggerNodeType + SLAExpiredTriggerNodeType, PipeAutomationConfig once-only firing, dispatch_pipe_sla_automations task (Wave 2)

### Phase 6: Start Form
**Goal**: Users and external guests can submit a Start Form to create a card in the first phase of a pipe — the form captures initial required data and the card enters phase rules validation immediately
**Depends on**: Phase 4
**Requirements**: FORM-01, FORM-02, FORM-03, FORM-04
**Success Criteria** (what must be TRUE):
  1. An admin can configure a Start Form for a pipe by selecting which fields appear on the form
  2. A logged-in user can fill the Start Form and a card is created in the first phase with the submitted field values
  3. An admin can generate a public shareable link for the Start Form that works without a Baserow account
  4. A guest user who submits the Start Form via the public link sees a confirmation and a card is created in the first phase automatically
**Plans**: 2 plans in 2 waves

Plans:
- [ ] 06-01-PLAN.md — StartForm model + migration, StartFormHandler (get/update/submit), admin config REST API (GET/PATCH), authenticated submission endpoint, auto-create on pipe init, user=None safety in CardHandler (Wave 1)
- [ ] 06-02-PLAN.md — Public guest access: AllowAny endpoints with IP rate limiting, standalone Vue form page at /start-form/:token, API service, confirmation UX, "Powered by Baserow" footer (Wave 2)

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

### Phase 8: Wire SLA Lifecycle
**Goal:** SLA deadlines are initialized on card creation, reset on phase transitions, and frozen on terminal phases — making the SLA governance system fully functional end-to-end
**Depends on:** Phase 3, Phase 7
**Requirements:** SLA-01, SLA-02, SLA-03, SLA-04, SLA-06, SLA-07, SLA-08, AUTO-03, AUTO-04
**Gap Closure:** Closes gaps from v1.0 audit — SLA lifecycle disconnected
**Success Criteria** (what must be TRUE):
  1. Creating a card initializes SLA phase and pipe deadlines based on SLAPolicy
  2. Moving a card to a new phase resets the phase deadline
  3. Moving a card to a done phase freezes all SLA timers
  4. The SLA sweep Celery task correctly identifies late and expired cards
  5. SLA automation triggers (AUTO-03, AUTO-04) fire when cards breach SLA thresholds

Plans:
- [ ] 08-01-PLAN.md — Wire SLA lifecycle into create_card/transition_card, add approaching (75%) state to sweep, change sweep interval to 5 min (Wave 1)
- [ ] 08-02-PLAN.md — Frontend: SLABadge approaching variant, CardDetailPanel SLA timeline with deadlines and time remaining (Wave 2)

### Phase 9: Fix Rule Modal & Search
**Goal:** Rule violation modal displays required fields correctly and kanban search returns matching cards — closing the remaining frontend/backend integration gaps
**Depends on:** Phase 7
**Requirements:** RULE-02, RULE-03, VIEW-02, VIEW-05
**Gap Closure:** Closes gaps from v1.0 audit — key mismatch and search lookup
**Success Criteria** (what must be TRUE):
  1. When a card move is blocked by phase rules, the modal shows the specific fields that need to be filled
  2. The user can fill required fields in the modal and complete the blocked move
  3. Searching by card title in the kanban filter bar returns matching cards
  4. Search works regardless of how the title field is stored in the card data JSONField

**Plans:** 2/2 plans complete

Plans:
- [ ] 09-01-PLAN.md — Fix rule modal key mismatch + blur validation + partial save on cancel (frontend)
- [ ] 09-02-PLAN.md — Fix backend search with dynamic field IDs + drop zone rule hints (backend + frontend)

### Phase 10: Fix Celery SLA Queue
**Goal:** The `pipe_sla` Celery queue is consumed by a worker so the SLA sweep task runs automatically — closing the last 4 unsatisfied requirements
**Depends on:** Phase 8
**Requirements:** SLA-03, SLA-04, AUTO-03, AUTO-04
**Gap Closure:** Closes critical infrastructure gap from v1.0 re-audit
**Success Criteria** (what must be TRUE):
  1. The `pipe_sla` queue is listed in the Celery worker's `-Q` argument
  2. The `sla_check_task` executes on schedule and marks overdue cards as late/expired
  3. SLA automation triggers (AUTO-03, AUTO-04) fire when the sweep detects breached thresholds

Plans:
- [ ] 10-01-PLAN.md — Add pipe_sla to Celery worker queue config, verify sweep execution end-to-end

### Phase 11: WebSocket Event Handlers
**Goal:** All 10 WebSocket event types broadcast by the backend have corresponding frontend handlers — the kanban board updates in real-time for all card and phase operations
**Depends on:** Phase 7
**Requirements:** VIEW-01, CARD-08
**Gap Closure:** Closes WebSocket integration gap from v1.0 re-audit (6 unhandled event types)
**Success Criteria** (what must be TRUE):
  1. Frontend handles phase_created, phase_updated, phase_deleted, and phases_reordered events
  2. Frontend handles card_restored event
  3. Frontend handles comment_created event
  4. Kanban board reflects all changes without requiring a page reload

**Plans:** 1/1 plans complete

Plans:
- [ ] 11-01-PLAN.md — Add frontend WebSocket handlers for all 6 missing event types (phase lifecycle, card_restored, comment_created) + store mutations, column animations, drag conflict, live comments

### Phase 12: Admin Configuration UI
**Goal:** Admins can configure WorkCalendar, SLAPolicy, StartForm, and PhaseRule settings from the frontend UI — no API-only configuration required
**Depends on:** Phase 7
**Requirements:** SLA-05, FORM-01
**Gap Closure:** Closes admin UI integration gap from v1.0 re-audit
**Success Criteria** (what must be TRUE):
  1. Admin can configure Work Calendar (business hours, working days, holidays) from the pipe settings UI
  2. Admin can configure SLA policies (phase/pipe time limits) from the pipe settings UI
  3. Admin can configure Start Form fields from the pipe settings UI
  4. Admin can manage Phase Rules from the phase settings UI

Plans:
- [ ] 12-01-PLAN.md — Pipe settings panel with WorkCalendar + SLAPolicy configuration tabs
- [ ] 12-02-PLAN.md — StartForm configuration UI + PhaseRule management UI

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7

Note: Phase 3 (SLA Governance) and Phase 4 (Phase Rules) both depend only on Phase 2 and can be planned in parallel, but must both complete before Phase 5.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 3/3 | Complete | 2026-02-25 |
| 2. Core Models | 4/4 | Complete   | 2026-02-25 |
| 3. SLA Governance | 3/3 | Complete   | 2026-02-26 |
| 4. Phase Rules | 1/2 | In Progress|  |
| 5. Automations | 2/2 | Complete   | 2026-02-26 |
| 6. Start Form | 2/2 | Complete   | 2026-02-26 |
| 7. Kanban View | 4/4 | Complete   | 2026-02-26 |
| 8. Wire SLA Lifecycle | 2/2 | Complete   | 2026-02-26 |
| 9. Fix Rule Modal & Search | 2/2 | Complete   | 2026-02-27 |
| 10. Fix Celery SLA Queue | 1/1 | Complete   | 2026-02-27 |
| 11. WebSocket Event Handlers | 1/1 | Complete    | 2026-02-27 |
| 12. Admin Configuration UI | 2/2 | Complete    | 2026-02-27 |
