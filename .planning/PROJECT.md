# Baserow — Pipefy Clone Extension

## What This Is

A business orchestration and workflow management extension built on top of Baserow's existing no-code platform. Adds Pipefy-style workflow capabilities (Pipes, Phases, Cards) as a new application type, enabling non-technical users to design and manage sequential business processes with SLA governance, automated phase transitions, and enterprise-grade data validation. Shipped as a fully functional Kanban board with drag-drop, real-time updates, and admin configuration UI.

## Core Value

Users can create visual workflow pipelines where work items (Cards) flow through sequential phases with enforced rules, time-based SLAs, and automated actions — all built on Baserow's existing field system, permissions, and real-time infrastructure.

## Requirements

### Validated

- ✓ Pipe application type (new app type in workspace) — v1.0
- ✓ Phases as sequential state machines within a Pipe — v1.0
- ✓ Cards as work items that flow through Phases — v1.0
- ✓ Start Forms for Card creation with initial field capture — v1.0
- ✓ Phase-level required fields and conditional progression — v1.0
- ✓ SLA governance (per-phase and per-pipe time limits) — v1.0
- ✓ Business hours calculation (exclude weekends/holidays) — v1.0
- ✓ SLA alert tiers (late, overdue, expired) — v1.0
- ✓ Phase transition automations (triggers + actions) — v1.0
- ✓ New field types: currency, CPF/CNPJ, assignee_select, connector — v1.0
- ✓ Kanban view for Pipes (cards across phases) — v1.0
- ✓ Card audit trail and lifecycle history — v1.0
- ✓ Public Start Form with guest access — v1.0
- ✓ Real-time WebSocket updates for all pipe operations — v1.0
- ✓ Admin configuration UI (WorkCalendar, SLA, StartForm, PhaseRules) — v1.0

### Active

<!-- Next milestone scope — to be defined via /gsd:new-milestone -->

(None yet — run `/gsd:new-milestone` to define v1.1 scope)

### Out of Scope

- GraphQL API — REST-first approach, consistent with Baserow codebase
- iPaaS/native connectors (SAP, Salesforce, etc.) — Complex integrations, v1.2+
- Service Portals — Public-facing portals with branding, v1.1+
- Request Tracker — External status tracking via email, v1.1+
- PipeSign (digital signatures) — Legal/compliance feature, v1.2+
- AI IDP (Intelligent Document Processing) — AI subsystem, v1.2+
- BYOK AI key management — Enterprise feature, v1.2+
- Tier/quota system — Pricing infrastructure, v1.3+
- Analytics/BI Pro — Advanced dashboard features, v1.1+
- Connected Pipes synchronization — Cross-pipe relational sync, v1.1+
- Round Robin assignment — Workload balancing, v1.1+
- Retroactive SLA recalculation — Anti-feature: high complexity, low value
- Live SLA timer countdown display — Anti-feature: performance concern, polling overhead
- Per-user work calendars — Anti-feature: per-pipe calendars are sufficient

## Context

**Current State:** Shipped v1.0 with 17,510 LOC (7,882 Python + 9,628 Vue/JS) across 498 files. Full Pipefy-style workflow engine operational with Kanban board, SLA governance, phase rules, automations, and admin configuration.

**Tech Stack:** Django 5.x backend, Nuxt 2/Vue 2 frontend, PostgreSQL, Redis, Celery. Follows Baserow's Type/Registry/Handler/Service pattern throughout.

**Known Tech Debt:**
- Phase 01 missing VERIFICATION.md (10 requirements confirmed working)
- `_SLA_INDICATOR_COLORS` missing `approaching` key
- No SUMMARY.md frontmatter tooling

## Constraints

- **Tech stack**: Must build on existing Baserow stack (Django, DRF, Nuxt/Vue, PostgreSQL, Redis, Celery)
- **Architecture**: New `pipe` application type — clean separation from existing `database` type
- **API**: REST only — no GraphQL
- **Compatibility**: Must not break existing Baserow features (database, builder, automation, dashboard)
- **Data structures**: Reuse existing field system — no unnecessary new models beyond what workflows require
- **Patterns**: Follow Baserow's established Type/Registry/Handler/Service patterns

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| New `pipe` application type | Clean separation from database, own models, own lifecycle | ✓ Good |
| REST API only (no GraphQL) | Consistent with codebase, simpler, avoids infrastructure overhead | ✓ Good |
| Reuse existing field type system | Baserow already has 28 field types; extend with 5 new ones | ✓ Good |
| Core workflow first, portals/AI/iPaaS later | Scope control; workflow engine is the foundation everything else depends on | ✓ Good |
| Immutable CardPhaseHistory from day one | Audit trail integrity; no retroactive edits allowed | ✓ Good |
| select_for_update in transition_card | Race condition prevention for concurrent card moves | ✓ Good |
| UTC storage for SLA deadlines with zoneinfo | Python 3.14 compatible; correct DST handling | ✓ Good |
| First-class automation trigger nodes | Avoids infinite loop risk from generic signal routing | ✓ Good |
| PositiveIntegerField (not FK) for cross-references | Avoids cascade complexity; used for RequiredFieldRule.field_id, ConnectorField, PipeAutomationConfig.card_id | ✓ Good |
| pipe_sla dedicated Celery queue | Isolates SLA sweep from general task processing | ✓ Good |

---
*Last updated: 2026-02-27 after v1.0 milestone*
