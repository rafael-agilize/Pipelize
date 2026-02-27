# Requirements: Baserow — Pipefy Clone Extension

**Defined:** 2026-02-25
**Core Value:** Users can create visual workflow pipelines where Cards flow through sequential Phases with enforced rules, SLAs, and automated actions.

## v1.0 Requirements

Requirements for the Core Workflow Engine milestone. Each maps to roadmap phases.

### Pipe Foundation

- [x] **PIPE-01**: User can create a Pipe application within a workspace
- [x] **PIPE-02**: User can configure pipe settings (name, icon, description)
- [x] **PIPE-03**: User can delete and restore a pipe (trash/recycle bin)
- [x] **PIPE-04**: User can duplicate a pipe within the same workspace
- [x] **PIPE-05**: User can create, rename, reorder, and delete phases within a pipe
- [x] **PIPE-06**: User can configure phase-specific field visibility (show/hide fields per phase)
- [x] **PIPE-07**: User can view all pipes in a workspace with application sidebar integration

### Card Lifecycle

- [x] **CARD-01**: User can create a card in the first phase of a pipe
- [x] **CARD-02**: User can view card detail with all field values and phase indicator
- [x] **CARD-03**: User can edit card field values
- [x] **CARD-04**: User can move a card to a different phase (drag-and-drop or manual)
- [x] **CARD-05**: User can delete a card (soft delete with trash)
- [x] **CARD-06**: Cards display a per-pipe sequential number (#1, #2, #3...)
- [x] **CARD-07**: User can view immutable card audit trail (phase transitions, field changes, assignments)
- [x] **CARD-08**: User can add threaded comments on a card
- [x] **CARD-09**: User can filter and sort cards within a phase

### Phase Rules

- [x] **RULE-01**: Admin can define required fields per phase that must be filled before card progression
- [x] **RULE-02**: System blocks card movement to next phase if required fields are empty
- [x] **RULE-03**: User sees clear validation errors when attempting blocked transitions
- [x] **RULE-04**: Admin can configure conditional field visibility based on current phase

### Start Form

- [x] **FORM-01**: Admin can configure a Start Form for a pipe with selected initial fields
- [x] **FORM-02**: User can create a card via the Start Form (captures required initial data)
- [x] **FORM-03**: Start Form can be shared as a public link (guest access without Baserow account)
- [x] **FORM-04**: Start Form submissions create cards in the first phase automatically

### SLA Governance

- [x] **SLA-01**: Admin can set a time limit (lead time) per phase
- [x] **SLA-02**: Admin can set an end-to-end time limit per pipe
- [x] **SLA-03**: System marks cards as "late" when phase lead time is exceeded
- [x] **SLA-04**: System marks cards as "expired" when pipe-level time limit is exceeded
- [x] **SLA-05**: Admin can configure a Work Calendar (business hours, weekends, holidays)
- [x] **SLA-06**: SLA calculations respect business hours only (exclude non-working time)
- [x] **SLA-07**: Cards display visual SLA indicators (yellow for late, red for expired)
- [x] **SLA-08**: SLA status is visible in both card detail and kanban board views

### Automation Integration

- [x] **AUTO-01**: New trigger: "Card enters phase" fires when a card transitions into a specific phase
- [x] **AUTO-02**: New trigger: "Card leaves phase" fires when a card transitions out of a phase
- [x] **AUTO-03**: New trigger: "Card late" fires when a card's phase SLA is breached
- [x] **AUTO-04**: New trigger: "Card expired" fires when a card's pipe SLA is breached
- [x] **AUTO-05**: Existing automation actions (email, Slack, HTTP, update fields) work with pipe card context

### New Field Types

- [x] **FTYP-01**: Currency field with localized formatting (BRL, USD, EUR) and multi-currency support
- [x] **FTYP-02**: CPF field with Brazilian individual tax ID algorithmic validation
- [x] **FTYP-03**: CNPJ field with Brazilian company tax ID algorithmic validation
- [x] **FTYP-04**: Assignee select field linked to workspace members with assignment notifications
- [x] **FTYP-05**: Connector field linking pipe cards to Database table records or other Pipe cards

### Pipe Kanban View

- [x] **VIEW-01**: Dedicated Kanban board view showing cards grouped by phases as columns
- [x] **VIEW-02**: Drag-and-drop card movement between phases (enforces phase rules)
- [x] **VIEW-03**: SLA visual indicators on kanban cards (color-coded status)
- [x] **VIEW-04**: Card preview on hover/click within kanban view
- [x] **VIEW-05**: Kanban view supports filtering and sorting cards

## v1.1 Requirements

Deferred to next milestone. Tracked but not in current roadmap.

### Service Portals

- **PORT-01**: Admin can create a public-facing service portal for a pipe
- **PORT-02**: Portal supports white-label branding (logo, colors, custom domain)
- **PORT-03**: External users can track card status via emailed link (Request Tracker)

### Connected Pipes

- **CONN-01**: User can create relational connections between Pipes
- **CONN-02**: Parent/child card relationships with cross-pipe synchronization
- **CONN-03**: Updates to connected database records reflect in all active cards

### Advanced Automation

- **AADV-01**: Round Robin assignment distribution for workload balancing
- **AADV-02**: Dynamic email template generation with card field interpolation
- **AADV-03**: Conditional phase routing (skip/branch phases based on field values)

### Analytics

- **ANLT-01**: Pipe-level analytics dashboard (throughput, cycle time, bottlenecks)
- **ANLT-02**: SLA compliance reports per phase and per pipe

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| GraphQL API | REST-first approach, consistent with Baserow codebase |
| iPaaS/native connectors (SAP, Salesforce, etc.) | Complex integrations, defer to v1.2+ |
| PipeSign (digital signatures) | Legal/compliance feature, defer to v1.2+ |
| AI IDP (Intelligent Document Processing) | AI subsystem, defer to v1.2+ |
| BYOK AI key management | Enterprise feature, defer to v1.2+ |
| Tier/quota system | Pricing infrastructure, defer to v1.3+ |
| Retroactive SLA recalculation | Anti-feature per research — high complexity, low value |
| Live SLA timer countdown display | Anti-feature per research — performance concern, polling overhead |
| Per-user work calendars | Anti-feature per research — per-pipe calendars are sufficient |
| Native conditional phase routing | Use automation engine instead — more flexible and composable |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| PIPE-01 | Phase 1 | Complete |
| PIPE-02 | Phase 1 | Complete |
| PIPE-03 | Phase 1 | Complete |
| PIPE-04 | Phase 1 | Complete |
| PIPE-07 | Phase 1 | Complete |
| FTYP-01 | Phase 1 | Complete |
| FTYP-02 | Phase 1 | Complete |
| FTYP-03 | Phase 1 | Complete |
| FTYP-04 | Phase 1 | Complete |
| FTYP-05 | Phase 1 | Complete |
| PIPE-05 | Phase 2 | Complete |
| PIPE-06 | Phase 2 | Complete |
| CARD-01 | Phase 2 | Complete |
| CARD-02 | Phase 2 | Complete |
| CARD-03 | Phase 2 | Complete |
| CARD-04 | Phase 2 | Complete |
| CARD-05 | Phase 2 | Complete |
| CARD-06 | Phase 2 | Complete |
| CARD-07 | Phase 2 | Complete |
| CARD-08 | Phase 2 | Complete |
| CARD-09 | Phase 2 | Complete |
| SLA-01 | Phase 8 | Complete |
| SLA-02 | Phase 8 | Complete |
| SLA-03 | Phase 8 | Complete |
| SLA-04 | Phase 8 | Complete |
| SLA-05 | Phase 3 | Complete |
| SLA-06 | Phase 8 | Complete |
| SLA-07 | Phase 8 | Complete |
| SLA-08 | Phase 8 | Complete |
| RULE-01 | Phase 4 | Complete |
| RULE-02 | Phase 9 | Complete |
| RULE-03 | Phase 9 | Complete |
| RULE-04 | Phase 4 | Complete |
| AUTO-01 | Phase 5 | Complete |
| AUTO-02 | Phase 5 | Complete |
| AUTO-03 | Phase 8 | Complete |
| AUTO-04 | Phase 8 | Complete |
| AUTO-05 | Phase 5 | Complete |
| FORM-01 | Phase 6 | Complete |
| FORM-02 | Phase 6 | Complete |
| FORM-03 | Phase 6 | Complete |
| FORM-04 | Phase 6 | Complete |
| VIEW-01 | Phase 7 | Complete |
| VIEW-02 | Phase 9 | Complete |
| VIEW-03 | Phase 7 | Complete |
| VIEW-04 | Phase 7 | Complete |
| VIEW-05 | Phase 9 | Complete |

**Coverage:**
- v1.0 requirements: 47 total
- Satisfied: 36
- Pending (gap closure): 11 (Phase 8: 9, Phase 9: 4 — some overlap with satisfied)
- Mapped to phases: 47
- Unmapped: 0

---
*Requirements defined: 2026-02-25*
*Last updated: 2026-02-25 — traceability table populated after roadmap creation*
