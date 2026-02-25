# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-02-25)

**Core value:** Users can create visual workflow pipelines where Cards flow through sequential Phases with enforced rules, SLAs, and automated actions — built on Baserow's existing infrastructure
**Current focus:** Phase 1 — Foundation

## Current Position

Phase: 1 of 7 (Foundation)
Plan: 0 of 3 in current phase
Status: Ready to plan
Last activity: 2026-02-25 — Roadmap created, 7 phases derived from 47 requirements across 8 categories

Progress: [░░░░░░░░░░] 0%

## Performance Metrics

**Velocity:**
- Total plans completed: 0
- Average duration: —
- Total execution time: —

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend:**
- Last 5 plans: —
- Trend: —

*Updated after each plan completion*

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Roadmap]: Build order is non-negotiable — field types before models, models before SLA/rules, rules before automations and Start Form, Kanban last
- [Phase 1]: Validate django-money==3.6.0 Python 3.14 compatibility before committing; fallback is DecimalField + CharField for BRL-only
- [Phase 2]: CardPhaseHistory is immutable from day one; select_for_update in CardService.transition_card() from day one (race condition prevention)
- [Phase 3]: Always store SLA deadlines in UTC; use zoneinfo (not pytz); never use businesstimedelta or workalendar (Python 3.14 incompatible)
- [Phase 5]: Phase transition automations must be first-class trigger nodes — do not route through generic rows_updated signal (infinite loop risk)

### Pending Todos

None yet.

### Blockers/Concerns

- [Pre-Phase 1]: django-money==3.6.0 Python 3.14 compatibility unverified — validate before Phase 1 execution
- [Pre-Phase 1]: ConnectorFieldType scope not fully specified — links to database rows, external URLs, or both? Clarify before field type design
- [Pre-Phase 1]: Single vs. multiple assignees not decided — affects AssigneeSelectFieldType model and UI

## Session Continuity

Last session: 2026-02-25
Stopped at: Roadmap written, STATE.md initialized — ready to run /gsd:plan-phase 1
Resume file: None
