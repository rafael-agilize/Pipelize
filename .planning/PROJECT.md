# Baserow — Pipefy Clone Extension

## What This Is

A business orchestration and workflow management extension built on top of Baserow's existing no-code platform. This adds Pipefy-style workflow capabilities (Pipes, Phases, Cards) as a new application type, enabling non-technical users to design and manage sequential business processes with SLA governance, automated phase transitions, and enterprise-grade data validation.

## Core Value

Users can create visual workflow pipelines where work items (Cards) flow through sequential phases with enforced rules, time-based SLAs, and automated actions — all built on Baserow's existing field system, permissions, and real-time infrastructure.

## Requirements

### Validated

<!-- Shipped and confirmed valuable — Baserow's existing capabilities. -->

- ✓ 28 field types (text, number, date, select, file, link_row, formula, etc.)
- ✓ 6 view types (grid, gallery, form, kanban, calendar, timeline)
- ✓ Full automation system (triggers + actions, 12+ node types)
- ✓ Webhooks (9 event types)
- ✓ Enterprise RBAC (7 roles, 100+ permissions)
- ✓ No-code Builder application
- ✓ Dashboard with widgets
- ✓ REST API with OpenAPI schema
- ✓ SSO (SAML, OAuth2), 2FA
- ✓ Audit logs, data sync, AI integration
- ✓ Real-time WebSocket collaboration
- ✓ Plugin/registry architecture for extensibility

### Active

<!-- Current scope — v1.0 Milestone: Core Workflow Engine -->

- [ ] Pipe application type (new app type in workspace)
- [ ] Phases as sequential state machines within a Pipe
- [ ] Cards as work items that flow through Phases
- [ ] Start Forms for Card creation with initial field capture
- [ ] Phase-level required fields and conditional progression
- [ ] SLA governance (per-phase and per-pipe time limits)
- [ ] Business hours calculation (exclude weekends/holidays)
- [ ] SLA alert tiers (late, overdue, expired)
- [ ] Phase transition automations (triggers + actions)
- [ ] New field types: currency, CPF/CNPJ, assignee_select, connector
- [ ] Kanban view for Pipes (cards across phases)
- [ ] Card audit trail and lifecycle history

### Out of Scope

<!-- Deferred to future milestones with reasoning. -->

- GraphQL API — REST-first approach, consistent with Baserow codebase
- iPaaS/native connectors (SAP, Salesforce, etc.) — Complex integrations, v1.1+
- Service Portals — Public-facing portals with branding, v1.1+
- Request Tracker — External status tracking via email, v1.1+
- PipeSign (digital signatures) — Legal/compliance feature, v1.2+
- AI IDP (Intelligent Document Processing) — AI subsystem, v1.2+
- BYOK AI key management — Enterprise feature, v1.2+
- Tier/quota system — Pricing infrastructure, v1.3+
- Analytics/BI Pro — Advanced dashboard features, v1.1+
- Connected Pipes synchronization — Cross-pipe relational sync, v1.1+
- Round Robin assignment — Workload balancing, v1.1+

## Context

**Existing Codebase:** Baserow is a production-grade, open-source no-code platform with a Django backend, Nuxt/Vue frontend, and a highly extensible plugin architecture using registry patterns. Every major feature type (fields, views, applications, automations, etc.) follows a consistent `Type` + `Registry` + `Handler` + `Service` pattern.

**Architecture Approach:** The Pipe application type will be registered as a new application type alongside `database`, `builder`, `automation`, and `dashboard`. It will reuse Baserow's existing field type system, permission framework, WebSocket infrastructure, and REST API patterns. This avoids creating unnecessary data structures while adding workflow-specific behavior (phases, SLAs, card lifecycle).

**Key Baserow Patterns to Follow:**
- `ApplicationType` registry for the new Pipe app
- `FieldType` registry for new field types (currency, CPF/CNPJ, assignee_select, connector)
- `ViewType` registry if custom views are needed
- Handler/Service layer separation for business logic
- Django models with `PolymorphicContentTypeMixin` for type hierarchy
- REST API with DRF serializers and viewsets
- Nuxt module with store/components/pages for frontend

**Reference:** Pipefy PRD (provided by user) serves as the feature specification for the target behavior.

## Constraints

- **Tech stack**: Must build on existing Baserow stack (Django, DRF, Nuxt/Vue, PostgreSQL, Redis, Celery)
- **Architecture**: New `pipe` application type — clean separation from existing `database` type
- **API**: REST only for v1.0 — no GraphQL
- **Compatibility**: Must not break existing Baserow features (database, builder, automation, dashboard)
- **Data structures**: Reuse existing field system — no unnecessary new models beyond what workflows require
- **Patterns**: Follow Baserow's established Type/Registry/Handler/Service patterns

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| New `pipe` application type | Clean separation from database, own models, own lifecycle | — Pending |
| REST API only (no GraphQL) | Consistent with codebase, simpler, avoids infrastructure overhead | — Pending |
| Reuse existing field type system | Baserow already has 28 field types; extend with 4 new ones | — Pending |
| Core workflow first, portals/AI/iPaaS later | Scope control; workflow engine is the foundation everything else depends on | — Pending |

---
*Last updated: 2026-02-25 after milestone v1.0 initialization*
