# Feature Research

**Domain:** Pipefy-style workflow/pipe engine on top of existing no-code platform (Baserow)
**Researched:** 2026-02-25
**Confidence:** HIGH (primary sources: Pipefy official help docs, developer API reference, community forums)

---

## Framing: What Baserow Already Has vs What Is NEW

This research is scoped to the **new behavior** required. Baserow already ships:
- Kanban view (single_select grouping, drag-drop cards)
- Form views (field validation, required fields, public links)
- Automation engine (triggers, actions, conditions)
- RBAC (7 roles, 100+ permissions)
- Audit logs (existing platform-level)
- Real-time WebSocket collaboration
- 28 field types

The analysis below explicitly marks what Baserow already covers and what is genuinely NEW.

---

## How Pipes Differ from Baserow's Existing Kanban

Baserow's Kanban view groups rows by a `single_select` field value. Moving a card changes that field value. There is no process semantics — any row can be in any column, nothing is enforced, there is no entry gate, no exit gate, and no time dimension.

A Pipefy Pipe adds the following behaviors that do NOT exist in Baserow's Kanban:

| Behavior | Baserow Kanban | Pipefy Pipe |
|----------|---------------|-------------|
| Column semantics | Visual grouping by field value | Formal process phase with own field set |
| Card creation | Any row creation puts row in table | Start Form gates entry; card lands in Phase 1 |
| Moving between stages | Always free — drag to any column | Can be blocked by required field gates |
| Fields per stage | All fields on all rows always | Each phase has its own field subset |
| Time tracking | None | Per-phase SLA timer + per-pipe expiry timer |
| Completion state | No concept | Done/Final phase ends lifecycle |
| Expired/overdue state | No concept | Three alert tiers with visual indicators |
| Card lifecycle states | Active only | Active, Done, Expired, Deleted |
| Audit per card | Platform-level log | Per-card activity feed with every event |
| Card entry control | None | Start Form (authenticated or public guest) |

---

## How Phase State Machines Differ from Simple Columns

A Phase is NOT just a column with a name. It is a state machine node with:

1. **Own field set** — each phase defines which fields exist within it. Field definitions live at the phase level; field values live on the card. Cards entering a phase have access to that phase's fields plus any cross-phase-editable fields from prior phases.
2. **Required field gates** — a card cannot be moved to the next phase if required fields in the current phase are unfilled. This is enforced at the API level, not just client-side.
3. **Phase-level SLA timer** — each phase starts a countdown when a card enters. If exceeded, a late alert fires (yellow clock icon on card, count shown on phase header).
4. **Phase-level assignees** — a default assignee can be configured per phase; cards entering the phase can be auto-assigned.
5. **Entry/exit control** — phases can be marked `can_receive_card_directly = false`, meaning cards can only arrive via the preceding phase (no drag-drop bypass).
6. **Final/Done designation** — one or more phases can be marked as "end of process." Cards moved there become inactive; they cannot be moved forward.
7. **Phase forms (shared)** — a phase can expose a shareable link requiring stakeholders (including non-pipe-members) to fill out that phase's fields. Distinct from the Start Form.

---

## How SLA Governance Works in Practice

Pipefy implements three distinct SLA scopes, each tracked separately on the card:

### SLA Tier 1: Per-Phase Late Alert
- Starts when a card enters a phase.
- Configured on the phase (minutes/hours/days).
- Fires when the card has been in the phase longer than the limit.
- Visual: yellow clock icon on card, count badge on phase column header.
- Trigger for automation: `card.late` event.

### SLA Tier 2: Per-Pipe Expiry Alert
- Starts at card creation.
- Configured at the pipe level (total lifecycle time limit).
- Fires when card has been in the pipe longer than the global limit.
- Visual: red clock symbol on card.
- Trigger for automation: `card.expired` event.
- Once expired, changing phase/pipe SLA settings does NOT retroactively clear the alert on existing cards.

### SLA Tier 3: Due Date Overdue Alert
- Based on an explicit due date field (date field on the card).
- Visual: gray (time remains) → yellow (approaching) → red (past due).
- Not a timer — it is a specific calendar datetime.

### Business Hours Calculation (Advanced SLA Rules)
Business hours exclusion is a separate "Advanced SLA Rules" feature that sits on top of the base alert system:
- Administrators define a **work week**: which days are active + operating hours per day (e.g., Mon-Fri, 09:00-18:00).
- **Holiday list**: specific dates excluded from countdown.
- **Timezone**: per-pipe or per-rule timezone configuration.
- The SLA countdown only ticks during designated working hours. Weekend seconds are not counted.
- Multiple work calendars can coexist in the same pipe (e.g., different teams or customers with different schedules).

### Escalation via Automations
Alert events (`card.late`, `card.expired`, `card.overdue`) are first-class automation triggers. Standard pattern:
1. Alert fires on card.
2. Automation trigger: "when card becomes late in phase X."
3. Automation actions: send email to assignee, send Slack message, reassign card, move card to escalation phase.

This means escalation is NOT a native built-in — it is composited from alert events + automations. This is important for implementation: the alert system must emit events that Baserow's existing automation engine can consume.

---

## How Start Forms Differ from Regular Baserow Form Views

Baserow already has form views that create rows. A Pipefy Start Form adds:

| Behavior | Baserow Form View | Pipefy Start Form |
|----------|------------------|-------------------|
| Creates new record | Yes | Yes (creates a Card in Phase 1) |
| Public link | Yes | Yes |
| Required fields | Yes | Yes |
| Conditional fields (show/hide) | Not native (formula workarounds) | Yes, native field conditionals |
| Landing destination | Table, any row | Always Phase 1 of the pipe |
| Access control | Public or internal | Public (guest) or authenticated pipe member |
| Phase relationship | None (flat form) | Locked to the pipe's entry point |
| Auto-triggers | No | card.create event fires; automation can run on submission |
| Pipe context | No | Carries pipe metadata; card ID auto-assigned |
| Internal vs external mode | No | Guests submit; pipe members see and process |

Key distinction: the Start Form is the **exclusive entry gate** for the pipe. Unlike Baserow's form view (which is an optional alternative view of a table), the Start Form IS the pipe's creation mechanism. There is exactly one Start Form per pipe. Phase forms are additional forms that collect supplemental information mid-lifecycle.

---

## How Card Lifecycle and Audit Trails Work

### Card States
A Pipefy card has these lifecycle states (distinct from phase position):

| State | When | Behavior |
|-------|------|---------|
| Active | Default — card is in a phase being worked | Fully editable, moveable |
| Done | Card moved to a "Final" phase | Inactive, cannot be moved forward, read-only |
| Expired | Card exceeded the pipe-level SLA | Still moveable but carries red alert forever (not retroactively cleared) |
| Deleted | Card explicitly deleted | Irreversible, all data lost |

"Done" and "Expired" are independent flags — a card can be both done AND expired (it finished, but too late).

### Card Audit Trail (Activities Tab)
Each card carries a per-card activity feed that records:
- Field value changes (who changed what field, from what to what value, timestamp)
- Phase transitions (who moved card, from phase → to phase, timestamp)
- Assignee changes
- Comment/attachment additions
- SLA alert events (when card became late, expired, overdue)
- Automation actions executed on the card

The card history panel is permanent and cannot be deleted or hidden. This is distinct from Baserow's platform-level audit log (which is workspace-wide). This is a **per-card, always-visible activity stream**.

Export: pipe admins can export audit logs for the last 30 days (excluding current day).

Webhook events mapped to audit events: `card.create`, `card.field_update`, `card.move`, `card.done`, `card.delete`, `card.late`, `card.expired`.

---

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist in any workflow/pipe engine. Missing these makes the product feel unfinished.

| Feature | Why Expected | Complexity | Baserow Already Has? | Notes |
|---------|--------------|------------|---------------------|-------|
| Pipe application type | Core data structure for the workflow engine | MEDIUM | No — new app type | New ApplicationType registration |
| Sequential phases (state machine) | Processes are ordered steps | MEDIUM | Partial — Kanban has columns but no enforcement | Phases need entry/exit rules, field ownership, SLA timers |
| Cards as work items | Something that flows through phases | LOW | Partial — Kanban rows exist but lack lifecycle states | Card needs Done/Expired states, sequential semantics |
| Start Form (entry gate) | Every process needs a standardized intake | MEDIUM | Partial — Form views exist but no pipe binding or guest mode | New: pipe-bound, creates card in Phase 1, public/guest access |
| Required fields blocking phase transition | Core compliance mechanism | MEDIUM | Partial — fields can be required in forms but do not block row movement | New: transition gate enforcement at API level |
| Per-phase SLA timer (late alert) | Teams need to know when work is stuck | MEDIUM | No | Phase-level timer with yellow clock indicator |
| Per-pipe expiry timer (expired alert) | Process-level time governance | MEDIUM | No | Pipe-level timer with red clock indicator |
| Due date overdue tracking | Calendar-based deadlines | LOW | Partial — date fields exist, no alert overlay | Visual alert tiers on due date field |
| Card activity feed (audit trail per card) | Accountability and process visibility | MEDIUM | No (only platform-level audit log) | Per-card immutable event log, always visible |
| Phase transition by drag-drop or move action | Expected UX from Kanban | LOW | Yes in Kanban view | Must respect required-field gates |
| Done/Final phase designation | Process must have an end | LOW | No | One or more phases marked as terminal |
| Card assignees | Work items need owners | LOW | Partial — row assignee fields possible but no first-class pipe concept | First-class assignee_select field type |
| Card comments | Collaboration on work items | LOW | No (field value comments only) | Per-card comment thread |
| Card attachments | Documents and files belong to the work item | LOW | Partial — file fields exist | Native attachment section on card view |
| Pipe Kanban view | Visual board of phases and cards | LOW | Partial — generic Kanban exists | Must render phase-level SLA indicators, card states |
| Card labels/tags | Categorize and filter cards | LOW | No native card-level label concept | Pipe-level label library, applied to cards |

### Differentiators (Competitive Advantage)

Features that set this workflow engine apart from basic Kanban boards.

| Feature | Value Proposition | Complexity | Baserow Already Has? | Notes |
|---------|------------------|------------|---------------------|-------|
| Business hours SLA calculation | SLA countdown excludes nights/weekends/holidays — real operational time | HIGH | No | Work calendar model, holiday list, timezone per pipe |
| Phase-level field ownership | Each phase has its own data schema; cards accumulate data as they progress | HIGH | No | Core differentiator from Kanban: phase fields are data capture steps, not just status |
| Conditional field visibility | Show/hide fields based on prior field values — reduces form complexity | MEDIUM | No | Phase and Start Form field conditionals |
| Phase-specific automations on entry/exit | Actions triggered when card enters/leaves a specific phase | MEDIUM | Partial — automations exist but not phase-scoped | New triggers: card_entered_phase, card_left_phase |
| SLA-triggered automations (escalation) | When card becomes late/expired, auto-assign, notify, or escalate | MEDIUM | Partial — automations exist, late/expired events don't | New trigger events: card.late, card.expired |
| Public Start Form with guest access | External requestors submit work without a Baserow account | MEDIUM | Partial — public forms exist but not pipe-bound | Guest submission creates card; guest cannot view pipe |
| Multiple Done phases | Different resolution types (Approved, Rejected, Archived) are all terminal | LOW | No | Phase attribute: `is_final = true`, multiple allowed |
| Card cloning | Duplicate a card with pre-filled fields for repetitive work items | LOW | No | Creates new card with copied field values |
| Pipe-level metrics / cycle time | Understand bottlenecks: average time in each phase | HIGH | No | Analytics: mean time in phase, SLA breach %, throughput |
| Phase forms (mid-workflow data collection) | Collect data from external parties without giving them full pipe access | MEDIUM | No | Shareable phase-specific form link |
| Card expiry auto-move | When card expires, automation moves it to a specific phase automatically | LOW | No | Composited from expiry event + automation |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Free-form phase ordering at card level | Users want flexibility to skip phases | Undermines process standardization — the entire value of a pipe over Kanban is enforced sequence | Allow explicit "skip to" only via admin automation, not open drag-drop |
| Real-time SLA countdown display | "Show seconds ticking down" feels urgent | Timer rendering at scale (thousands of cards) creates constant re-render burden; inaccurate with business hours | Show relative labels ("2h remaining", "Overdue by 3d") updated on load/event, not live |
| Retroactive SLA recalculation | "Fix the SLA for cards that already breached" | Cards that are already late cannot be retroactively un-lated; this creates audit integrity problems | New SLA rules apply only to new cards / new phase entries — document this clearly |
| Per-user custom work calendars | "My SLA should count my personal working hours" | Exponential complexity; conflicts between calendars cause impossible deadline calculations | Per-pipe work calendar is sufficient; per-user calendars deferred to v1.2+ |
| Branching/conditional phase routing (native) | "Route card to Phase A or Phase B based on field value" | Pipefy itself does not support conditional phase flows natively — they require automations; native branching makes the phase model non-linear | Use automation "move card to phase X when field Y = Z" — composited branching via existing automation engine |
| Inline phase editing while viewing card board | "Click to add a phase from the Kanban board" | Complex UX that conflicts with the pipe configuration being a separate admin concern | Separate pipe settings UI for phase management; board is for operating, not configuring |
| Comments visible to external form submitters | "Let the requester see the team's notes" | Guest submitters have no authentication; exposing card comments creates data leakage risk | Separate "requester updates" channel (v1.1+ Service Portal feature); internal comments stay internal |

---

## Feature Dependencies

```
Start Form
    └──requires──> Pipe (application type)
                       └──requires──> Phase (state machine model)
                                          └──requires──> Card (work item with lifecycle)

Phase SLA (late alert)
    └──requires──> Phase
    └──requires──> SLA timer model (start on entry, compare on check)

Pipe SLA (expiry alert)
    └──requires──> Pipe
    └──requires──> SLA timer model

Business Hours Calculation
    └──requires──> SLA timer model (wraps it)
    └──requires──> Work Calendar model (days/hours/holidays/timezone)

SLA-triggered Automations (escalation)
    └──requires──> SLA alert events (card.late, card.expired)
    └──requires──> Baserow Automation engine (already exists)

Phase Transition Automations (on entry/exit)
    └──requires──> Phase (entry/exit event hooks)
    └──requires──> Baserow Automation engine (already exists)

Card Audit Trail (per-card activity feed)
    └──requires──> Card
    └──requires──> Event emission on every card mutation

Card Labels
    └──requires──> Pipe (label library defined per pipe)
    └──requires──> Card

Conditional Field Visibility
    └──requires──> Phase (field set model)
    └──requires──> Field conditional rule model

Phase Forms (mid-workflow external data)
    └──requires──> Phase
    └──requires──> Start Form (same form infrastructure, different binding)

Pipe-level Metrics / Cycle Time
    └──requires──> Card audit trail (timestamps for phase entries/exits)
    └──requires──> Done/Expired state tracking
```

### Dependency Notes

- **Phases require Card model first:** Phase transition logic is meaningless without a card that carries state between phases.
- **SLA timers require Phase entry events:** The timer must start when card.move fires with the destination phase. Cannot be added on top of existing Kanban row moves — requires new event model.
- **Business hours requires SLA timers to exist first:** It is a wrapper around the base timer calculation, not a separate system.
- **Automations (escalation, phase transitions) depend on Baserow's existing automation engine:** This is an advantage — the engine already exists. The work is adding new trigger event types (`card.late`, `card.expired`, `card_entered_phase`, `card_left_phase`), not rebuilding automation logic.
- **Audit trail per card must be built from day one:** Retrofitting an immutable event log onto an existing card model is painful. The CardEvent model must be emitted from the Card service layer at creation time.
- **Start Form is NOT optional for v1:** Without it, the pipe lacks its entry gate. Users would have to create cards ad hoc without standardized intake, which removes the core value proposition over a plain Kanban board.

---

## MVP Definition

### Launch With (v1.0 — Core Workflow Engine)

These are the minimum features required for the pipe engine to be meaningfully better than Baserow's existing Kanban view.

- [ ] **Pipe application type** — workspace-level app registration, pipe settings, member management
- [ ] **Phases as sequential state machine** — ordered phases, each with own field set, phase types (active, final)
- [ ] **Cards with lifecycle states** — Active, Done, Expired; card title, assignees, created_at, card number/identifier
- [ ] **Start Form (entry gate)** — pipe-bound form, authenticated + public guest mode, creates card in Phase 1
- [ ] **Required field gates on transition** — card cannot leave phase if required fields unfilled; API-enforced
- [ ] **Per-phase late alert (SLA tier 1)** — configurable time limit per phase, yellow clock indicator, card.late event
- [ ] **Per-pipe expiry alert (SLA tier 2)** — configurable pipe-level time limit, red clock indicator, card.expired event
- [ ] **Business hours exclusion** — work calendar model (days, hours, holidays, timezone) applied to SLA timers
- [ ] **Phase transition automations** — new trigger events for card_entered_phase, card_left_phase wired to existing automation engine
- [ ] **SLA alert automations** — card.late and card.expired events as automation triggers
- [ ] **Card activity feed (audit trail)** — per-card immutable event log: field changes, phase moves, assignee changes, comments, SLA events
- [ ] **Pipe Kanban view** — phase columns with SLA indicator badges, card states, drag-drop with gate enforcement
- [ ] **Card comments and attachments** — collaboration on work items, distinct from field values
- [ ] **Card labels** — pipe-defined label library, applied to cards for filtering
- [ ] **New field types: currency, CPF/CNPJ, assignee_select, connector** — required by workflow domain

### Add After Validation (v1.1)

- [ ] **Conditional field visibility** — show/hide fields based on prior values; reduces form complexity
- [ ] **Phase forms (external data collection)** — shareable phase-specific link for external input mid-workflow
- [ ] **Pipe-level metrics / cycle time** — average time in phase, SLA breach %, throughput dashboard
- [ ] **Service Portals** — public-facing portal where requestors can track card status without pipe access
- [ ] **Connected Pipes** — cross-pipe card relationships and data synchronization
- [ ] **Request Tracker** — external status tracking via email reply chains
- [ ] **Round Robin card assignment** — workload distribution across assignees

### Future Consideration (v2+)

- [ ] **PipeSign (digital signatures)** — legal/compliance document signing within card workflow
- [ ] **AI IDP (Intelligent Document Processing)** — extract structured data from attachments automatically
- [ ] **Advanced analytics / BI Pro** — cross-pipe reporting, custom dashboards, trend analysis
- [ ] **iPaaS native connectors** — SAP, Salesforce, ServiceNow native integrations
- [ ] **Per-user work calendars** — individual SLA calendars for distributed global teams

---

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Pipe application type | HIGH | MEDIUM | P1 |
| Sequential phases (state machine) | HIGH | HIGH | P1 |
| Cards with lifecycle states | HIGH | MEDIUM | P1 |
| Start Form (entry gate) | HIGH | MEDIUM | P1 |
| Required field gates on transition | HIGH | MEDIUM | P1 |
| Per-phase late alert (SLA tier 1) | HIGH | MEDIUM | P1 |
| Per-pipe expiry alert (SLA tier 2) | HIGH | LOW | P1 |
| Business hours SLA exclusion | HIGH | HIGH | P1 |
| Card activity feed (audit trail) | HIGH | MEDIUM | P1 |
| Phase transition automations | HIGH | LOW | P1 |
| SLA alert automations | HIGH | LOW | P1 |
| Pipe Kanban view | HIGH | MEDIUM | P1 |
| Card comments and attachments | MEDIUM | LOW | P1 |
| New field types (currency, CPF, assignee, connector) | HIGH | MEDIUM | P1 |
| Card labels | MEDIUM | LOW | P2 |
| Conditional field visibility | MEDIUM | MEDIUM | P2 |
| Phase forms | MEDIUM | MEDIUM | P2 |
| Due date overdue alert (tier 3) | MEDIUM | LOW | P2 |
| Pipe-level metrics / cycle time | HIGH | HIGH | P2 |
| Multiple Done phases (different resolution types) | MEDIUM | LOW | P2 |
| Card cloning | LOW | LOW | P3 |
| Service Portals | HIGH | HIGH | P3 |
| Connected Pipes synchronization | MEDIUM | HIGH | P3 |
| Round Robin assignment | LOW | MEDIUM | P3 |

**Priority key:**
- P1: Must have for v1.0 launch — pipe engine is non-functional without these
- P2: Should have — add in v1.1 once core is validated
- P3: Nice to have — future milestones after product-market fit

---

## Competitor Feature Analysis

| Feature | Pipefy | Kissflow | Baserow Kanban (existing) | Our Pipe Engine |
|---------|--------|----------|--------------------------|-----------------|
| Phase-level field ownership | Yes — each phase has its own schema | Yes — per-step form fields | No — all fields always visible on every row | Build: field set per phase, values stored on card |
| Required field transition gates | Yes — API-enforced | Yes | No | Build: gate enforcement at card.move API |
| Three SLA alert tiers | Yes (late/expired/overdue) | SLA indicators | No | Build: all three tiers |
| Business hours exclusion | Yes (Advanced SLA) | Yes | No | Build: work calendar model |
| Start Form / entry gate | Yes — pipe-bound, public guest | Yes — process entry form | Partial — form view but not pipe-bound | Build: pipe-bound with guest mode |
| Per-card activity feed | Yes — immutable, always visible | Yes | No (platform-level log only) | Build: CardEvent model |
| Conditional field visibility | Yes — show/hide on prior values | Yes | No | Build for v1.1 |
| Pipe Kanban board | Yes — native view | Yes — process view | Yes — but no workflow semantics | Extend existing Kanban view with pipe semantics |
| Automation on phase transition | Yes — via automations | Yes | Partial — row-level triggers | Build: new phase-scoped trigger events |
| Escalation automations | Yes — via alert events | Yes | No | Build: card.late, card.expired triggers |
| Template library | Yes — 100+ templates | Yes | No | Defer — add after core is stable |
| Public portal for requestors | Yes (Service Portal) | Yes | No | Defer to v1.1 |
| Connected Pipes | Yes | Yes | No | Defer to v1.1 |
| AI-driven suggestions | Yes (2024+ feature) | Yes | Partial — AI field actions | Defer to v1.2+ |

---

## Sources

- [Pipefy Glossary — official help center](https://help.pipefy.com/en/articles/6584987-pipefy-glossary)
- [What are Pipes — Pipefy help center](https://help.pipefy.com/en/articles/614606-what-are-pipes)
- [What are Phases — Pipefy help center](https://help.pipefy.com/en/articles/614592-what-are-phases)
- [The basics about phases — Pipefy help center](https://help.pipefy.com/en/articles/614634-the-basics-about-phases)
- [Managing cards in a pipe — Pipefy help center](https://help.pipefy.com/en/articles/614630-managing-cards-in-a-pipe)
- [Create a start form — Pipefy help center](https://help.pipefy.com/en/articles/614596-create-a-start-form)
- [Advanced SLA rules — Pipefy help center](https://help.pipefy.com/en/articles/8809636-advanced-sla-rules)
- [Set up alerts in the pipe — Pipefy help center](https://help.pipefy.com/en/articles/625596-pipe-alerts)
- [Audit logs for Pipes and Cards — Pipefy help center](https://help.pipefy.com/en/articles/6357959-audit-logs-for-pipes-and-cards)
- [Phases — Pipefy Developer API reference](https://developers.pipefy.com/reference/phases)
- [Cards — Pipefy Developer API reference](https://developers.pipefy.com/reference/cards)
- [Moving cards through the pipe — Pipefy help center](https://help.pipefy.com/en/articles/614653-moving-cards-through-the-pipe)
- [What is a done card — Pipefy Community](https://community.pipefy.com/ask-the-community-43/what-is-a-done-card-2041)
- [Setting Working Hours for SLAs — Pipefy Community](https://community.pipefy.com/ideas/setting-working-hours-for-slas-238)
- [Card Done / Card Expired triggers — Pipedream](https://pipedream.com/apps/pipefy/triggers/card-done)
- [Workflow Management Software Features Checklist — ProcBay](https://procbay.com/blog/workflow-management-software-features-checklist/)

---
*Feature research for: Pipefy-style workflow/pipe engine on Baserow*
*Researched: 2026-02-25*
