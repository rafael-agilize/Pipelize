---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: unknown
last_updated: "2026-02-25T23:38:52.386Z"
progress:
  total_phases: 5
  completed_phases: 1
  total_plans: 14
  completed_plans: 5
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-02-25)

**Core value:** Users can create visual workflow pipelines where Cards flow through sequential Phases with enforced rules, SLAs, and automated actions — built on Baserow's existing infrastructure
**Current focus:** Phase 2 — Core Models

## Current Position

Phase: 2 of 7 (Core Models)
Plan: 2 of 3 in current phase — Plan 02-02 complete
Status: In progress
Last activity: 2026-02-25 — Plan 02-02 complete (Card model, CardPhaseHistory audit trail, CardHandler, CardService, REST API, WebSocket signals)

Progress: [█████░░░░░] 25%

## Performance Metrics

**Velocity:**
- Total plans completed: 4
- Average duration: 6.0 min
- Total execution time: 24 min

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01-foundation | 3 | 20 min | 6.7 min |
| 02-core-models | 2 | 9 min | 4.5 min |

**Recent Trend:**
- Last 5 plans: 5.4 min avg
- Trend: stable

*Updated after each plan completion*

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

### Pending Todos

None yet.

### Blockers/Concerns

- [Pre-Phase 1]: django-money==3.6.0 Python 3.14 compatibility unverified — validate before Phase 1 execution
- [Pre-Phase 1]: ConnectorFieldType scope not fully specified — links to database rows, external URLs, or both? Clarify before field type design
- [Pre-Phase 1]: Single vs. multiple assignees not decided — affects AssigneeSelectFieldType model and UI

## Session Continuity

Last session: 2026-02-25
Stopped at: Completed 02-02-PLAN.md — Card model, CardPhaseHistory audit trail, CardHandler, CardService, Card REST API, WebSocket signals implemented.
Resume file: None
