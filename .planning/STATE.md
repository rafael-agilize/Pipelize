---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: unknown
last_updated: "2026-02-27T23:24:53.117Z"
progress:
  total_phases: 12
  completed_phases: 12
  total_plans: 29
  completed_plans: 29
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-02-25)

**Core value:** Users can create visual workflow pipelines where Cards flow through sequential Phases with enforced rules, SLAs, and automated actions — built on Baserow's existing infrastructure
**Current focus:** Phase 12 — Admin Configuration UI

## Current Position

Phase: 12 of 12 (Admin Configuration UI) — Complete
Plan: 2 of 2 in current phase — Plan 12-02 complete
Status: Phase 12 Complete — All phases done
Last activity: 2026-02-27 — Plan 12-02 complete (PhaseRulesModal with CRUD for RequiredFieldRule entries; kebab menu on PhaseColumn with Manage Rules and Delete Phase; PipeKanbanBoard wired with rulesPhase state)

Progress: [████████████████████] 100%

## Performance Metrics

**Velocity:**
- Total plans completed: 9
- Average duration: 7.9 min
- Total execution time: 71 min

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01-foundation | 3 | 20 min | 6.7 min |
| 02-core-models | 4 | 27 min | 6.8 min |
| 03-sla-governance | 3 | 31 min | 10.3 min |
| 04-phase-rules | 1 | 4 min | 4.0 min |

**Recent Trend:**
- Last 5 plans: 6.8 min avg
- Trend: stable

*Updated after each plan completion*
| Phase 03-sla-governance P02 | 6 | 2 tasks | 5 files |
| Phase 03-sla-governance P03 | 9 | 2 tasks | 10 files |
| Phase 04-phase-rules P01 | 4 | 2 tasks | 13 files |
| Phase 04-phase-rules P02 | 2 | 2 tasks | 6 files |
| Phase 05-automations P01 | 4 | 2 tasks | 9 files |
| Phase 05-automations P02 | 6 | 2 tasks | 7 files |
| Phase 05-automations P03 | 3 | 2 tasks | 3 files |
| Phase 06-start-form P01 | 7 | 2 tasks | 11 files |
| Phase 06-start-form P02 | 4 | 2 tasks | 10 files |
| Phase 07-kanban-view P01 | 6 | 2 tasks | 10 files |
| Phase 07-kanban-view P02 | 13 | 2 tasks | 14 files |
| Phase 07-kanban-view P07-03 | 6 | 3 tasks | 8 files |
| Phase 07-kanban-view P04 | 2 | 2 tasks | 3 files |
| Phase 08-wire-sla-lifecycle P01 | 8 | 2 tasks | 6 files |
| Phase 08-wire-sla-lifecycle P02 | 1 | 2 tasks | 3 files |
| Phase 09-fix-rule-modal-search P01 | 89 | 2 tasks | 2 files |
| Phase 09-fix-rule-modal-search P02 | 2 | 2 tasks | 3 files |
| Phase 10 P01 | 1 | 2 tasks | 1 files |
| Phase 11-websocket-event-handlers P01 | 2 | 2 tasks | 5 files |
| Phase 12-admin-configuration-ui P01 | 4 | 2 tasks | 8 files |
| Phase 12 P02 | 3 | 2 tasks | 4 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Roadmap]: Build order is non-negotiable — field types before models, models before SLA/rules, rules before automations and Start Form, Kanban last
- [Phase 1]: Validate django-money==3.6.0 Python 3.14 compatibility before committing; fallback is DecimalField + CharField for BRL-only
- [01-01]: Pipe model uses db_default="" (not just default="") to ensure DB-level default for existing rows
- [01-01]: PipeApplicationType does NOT override select() — no pipe views until Phase 2+ frontend work
- [01-01]: getOrder() returns 30 placing Pipe after Database (20) and before Dashboard (80) in sidebar
- [Phase 2]: CardPhaseHistory is immutable from day one; select_for_update in CardService.transition_card() from day one (race condition prevention)
- [Phase 3]: Always store SLA deadlines in UTC; use zoneinfo (not pytz); never use businesstimedelta or workalendar (Python 3.14 incompatible)
- [Phase 5]: Phase transition automations must be first-class trigger nodes — do not route through generic rows_updated signal (infinite loop risk)
- [01-02]: Decimal(str(value)).quantize(Decimal("0.01")) is the ONLY safe currency conversion — never Decimal(float)
- [01-02]: AssigneeSelectField uses IntegerField (not FK) for Phase 1; workspace scoped via instance.table.database.workspace
- [01-02]: FTYP-04 assignment notifications deferred to Phase 2 (requires CARD-07 activity infrastructure)
- [01-03]: Non-blocking CPF/CNPJ validation — strip formatting, store raw digits, never raise on invalid checksum (CONTEXT.md)
- [01-03]: All-same-digit CPFs/CNPJs rejected via len(set(digits))==1 before checksum — pure Python, no external libs (Pitfall 2)
- [01-03]: ConnectorField uses SET_NULL (not CASCADE) on both FKs — field survives target deletion (Pitfall 4)
- [01-03]: ConnectorFieldType Phase 1 uses JSONField for linked IDs — full ManyToMany through-table deferred to Phase 2+
- [02-01]: unique_together on (pipe, order) omitted — OrderableMixin.order_objects() bulk update causes IntegrityError with uniqueness constraint during reordering
- [02-01]: PipePageType uses pipe_id as WebSocket group key — all phase and card events for a pipe broadcast to same group
- [02-01]: delete_phase guards Card import with try/except ImportError for pre-02-02 compatibility
- [Phase 02-core-models]: on_delete=PROTECT on current_phase FK provides DB-level safety net against phase deletion with cards
- [Phase 02-core-models]: CardPhaseHistory delete() requires _cascade kwarg — allows Django CASCADE while blocking direct deletion
- [Phase 02-core-models]: Migration 0003 written manually — test settings patch os.getenv blocking BASEROW_OSS_ONLY env var needed for makemigrations
- [02-03]: AdHocFilters not used for card filtering — requires GeneratedTableModel columns; Django JSONField lookups (data__field_<id>) map from filter__field_<id> query params
- [02-03]: One-level threading enforced at handler level (NestedReplyNotAllowedError) not DB level — clear error messages over complex check constraints
- [02-03]: CardTrashableItemType.restore() creates audit trail entry before sending card_restored signal — audit always consistent even if signal fails
- [Phase 02-04]: context_scope_name for phase list/create/reorder ops is 'pipe'; read/update/delete phase ops use 'pipe_phase'
- [Phase 02-04]: Permission checks go in views (not handlers) per Baserow convention; get_phase/get_card updated to select_related pipe__workspace
- [03-01]: holidays==0.91 does not exist; use holidays==0.83 (latest available, identical API)
- [03-01]: Work window 09:00-18:00 = 9h/day; add_business_hours(9) fills a full day, not add_business_hours(8)
- [03-01]: Nov 2 (Finados) is a SP public holiday; DST boundary tests must avoid it
- [03-01]: Migrations written manually; makemigrations blocked by premium/enterprise module absence
- [Phase 03-02]: SLA_STATUS_CHOICES defined at module top — must precede Card model declaration
- [Phase 03-02]: SLA fields added directly to Card model (Phase 2 already executed) — no mixin needed
- [Phase 03-02]: freeze_sla preserves sla_status unchanged — final status is audit record per CONTEXT.md
- [Phase 03-02]: Migration numbered 0008 (plan said 0005) — Phases 02-x already created migrations 0005-0007
- [03-03]: sla_check_task imported at module level in views.py to enable clean mock patching in tests
- [03-03]: CardSerializer carries SLA fields in both detail and list views — separating list/detail serializers deferred if perf needed
- [03-03]: PromiseProxy resolved via _get_current_object() in Singleton assertion test — Celery tasks are lazy proxies
- [04-01]: PhaseRuleType uses @property for model_class in RequiredFieldRuleType to avoid circular import at module level
- [04-01]: Permission model for rule writes reuses UpdatePhaseOperationType (pipe admin gate) per Baserow convention
- [04-01]: RequiredFieldRule.field_id is PositiveIntegerField (not FK) — avoids cascade complexity, matches ConnectorField pattern
- [04-01]: Migration 0010 numbered after 0009 (rename indexes) — written manually per project convention
- [Phase 04-02]: PhaseRuleViolationError handled via manual try/except in CardMoveView (not @map_exceptions) to return structured failed_rules JSON body
- [Phase 04-02]: UpdatePhaseSerializer uses context injection (context={'phase': phase}) for hidden+required contradiction validation
- [Phase 05-01]: Service types registered BEFORE node types in PipeConfig.ready() — after_register() calls start_listening() which requires service_type_registry to already have the service type
- [Phase 05-01]: card_phase_changed imported inside methods (not at module level) — avoids circular imports between pipe.signals and pipe.automation.service_types
- [Phase 05-01]: Wildcard phase support via Q(phase__isnull=True) | Q(phase=target_phase) — allows admins to trigger on any phase transition
- [05-02]: SLA trigger service types use programmatic dispatch (no signal) — SLA events originate from Celery sweep, not Django signals
- [05-02]: PipeAutomationConfig.card_id is PositiveIntegerField (not FK) — avoids cascade complexity, consistent with ConnectorField pattern
- [05-02]: dispatch_pipe_sla_automations wraps in transaction.atomic() with select_for_update — guarantees once-only firing under concurrent Celery workers
- [05-02]: reset_pipe_automation_config_on_transition resets late_fired but NOT expired_fired — phase SLA is per-phase, pipe SLA is cumulative
- [Phase 05-03]: _dispatch_depth flows through Django signal kwargs — recursion depth cap now reads from signal, not hardcoded 0
- [Phase 05-03]: run_sla_sweep uses identify-then-dispatch pattern — collect newly-breached cards before bulk update so automations fire once per breach
- [Phase 05-03]: reset_pipe_automation_config_on_transition inside transaction.atomic() in transition_card — reset rolls back with failed transition
- [06-01]: StartForm auto-created in create_default_phases() transaction — always exactly one StartForm per pipe from day one
- [06-01]: field_options JSONField array order IS the form field order — no separate order column needed, drag-to-reorder is a PATCH with reordered array
- [06-01]: user=None guarded in CardHandler.create_card() now (not deferred to 06-02) — cleaner than a last-minute patch
- [06-01]: migration numbered 0013 (plan said 0007 — pre-existing migrations already used 0007-0012)
- [06-02]: AllowAny + authentication_classes=[] on public views — disables JWT auth entirely for token-based endpoints
- [06-02]: REST_FRAMEWORK.setdefault('DEFAULT_THROTTLE_RATES') — additive pattern ensures start_form_anon registered regardless of concurrent-user throttle config
- [06-02]: /start-form/:token route path avoids collision with database module /form/:slug
- [06-02]: definePageMeta({ layout: false }) — no Baserow app chrome for standalone public form page
- [07-01]: ListPhasesOperationType used for kanban permission check — pipe-scope context, not phase-scope (ListCardsOperationType requires pipe_phase context)
- [07-01]: UserNotInWorkspace caught explicitly in kanban view and returned as 400 — consistent with other pipe API views
- [07-01]: Kanban migration numbered 0014 (plan said 0004 — pre-existing migrations 0004-0013 already used)
- [Phase 07-02]: registerModuleNuxtSafe with string path 'pipe/kanban' — array form requires parent namespace to exist; matches database store convention
- [Phase 07-02]: SLA status value is 'on_time' in backend (not 'on_track') — SLABadge validator accepts both for forward compat
- [Phase 07-02]: SidebarComponentPipe.selected() calls router.push directly — application/select Vuex action does not navigate
- [Phase 07-02]: extendPages consolidated into single callback; container restart required for route changes
- [Phase 07-03]: [07-03]: tippy.js content uses function form for fresh DOM reference; CardPreviewPopover hidden via display:none for DOM access without lifecycle issues
- [Phase 07-03]: [07-03]: KanbanService(this.$client) in components — matches core pattern; cancelDrag() before ruleFillData set (Pitfall 4 compliant)
- [Phase 07-04]: Keep scoped display:none rule intact for popover - only override via global tippy selector when element is appended to document.body
- [Phase 07-04]: data__title__icontains for backend search - Django JSONField supports nested key lookups with standard field lookups
- [Phase 08-wire-sla-lifecycle]: SLA hooks use local imports inside methods to avoid circular import chains
- [Phase 08-wire-sla-lifecycle]: SLA hook in transition_card executes BEFORE reset_pipe_automation_config_on_transition to prevent stale status
- [Phase 08-wire-sla-lifecycle]: SLA_CHECK_MINUTES changed from 1 to 5 — 5-minute interval sufficient for state detection accuracy
- [Phase 08-02]: formatDateTime added alongside existing formatDate — backward compat preserved
- [Phase 09-02]: Kanban search uses dynamic field IDs via Q() OR — card data uses str(field.id) keys, never literal "title"
- [Phase 09-02]: TEXT_FIELD_TYPES = (text, email, url, phone, cpf, cnpj) — all store string values, number/currency/date/select/assignee excluded
- [Phase 09-02]: Pure CSS amber border for rule-guarded drop zone — consistent with drop-valid/drop-source visual language, no emoji/locale key needed
- [Phase 09-02]: pipe_fields fetched once early in kanban view and reused at bottom (eliminates duplicate DB query)
- [Phase 09-01]: cancelAndSave triggered by cancel button, backdrop click, and ESC for consistent partial-save on all dismiss paths
- [Phase 09-01]: UPDATE_CARD_IN_STACK does not exist; board refreshes on next fetch after partial cancel save
- [Phase 10-fix-celery-sla-queue]: pipe_sla queue added to both Celery worker branches in docker-entrypoint.sh — standard and combined mode must always be kept in sync
- [Phase 11-websocket-event-handlers]: RELOCATE_CARDS_FROM_PHASE must run before REMOVE_PHASE to preserve orphaned cards during WS phase deletion
- [Phase 11-websocket-event-handlers]: highlightedPhaseIds uses plain object not Set for Vuex reactivity; phases_reordered debounced 200ms; cols-wrapper uses display:contents to preserve flex layout
- [Phase 12-01]: SLA tab uses table layout with two rows mapping to global SLAPolicy fields (phase_limit_hours, pipe_limit_hours) — not per-phase individual limits
- [Phase 12-01]: ISO weekday indices hardcoded as [{index:0,key:dayMon}...] array — prevents JS getDay() off-by-one bug
- [Phase 12-01]: field_options stays as ordered array on save — array order equals form field display order, never convert to object
- [Phase 12]: [12-02]: click-outside directive registered locally in PhaseColumn — no global registration needed
- [Phase 12]: [12-02]: drag-to-reorder is frontend-only (PhaseRule has no order field) — resets on reload, documented in modal
- [Phase 12]: [12-02]: add rule form and inline edit within modal — no nested modals per CONTEXT.md locked decision

### Pending Todos

None yet.

### Blockers/Concerns

- [Pre-Phase 1]: django-money==3.6.0 Python 3.14 compatibility unverified — validate before Phase 1 execution
- [Pre-Phase 1]: ConnectorFieldType scope not fully specified — links to database rows, external URLs, or both? Clarify before field type design
- [Pre-Phase 1]: Single vs. multiple assignees not decided — affects AssigneeSelectFieldType model and UI

## Session Continuity

Last session: 2026-02-27
Stopped at: Completed 12-02-PLAN.md — Built PhaseRulesModal with full CRUD for RequiredFieldRule (drag-to-reorder, click-to-expand edit, add/delete/toggle-active), PhaseColumn kebab menu (Manage Rules + Delete Phase), PipeKanbanBoard wired with rulesPhase state. Phase 12 complete — all 29 plans done.
Resume file: None
