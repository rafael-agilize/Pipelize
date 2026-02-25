# Phase 5: Automations - Context

**Gathered:** 2026-02-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Wire card phase-transition events and SLA alert events into Baserow's existing automation engine as first-class trigger types. Admins configure pipe automations through the existing automation builder UI. Triggers fire exactly once per event and cannot create infinite loops. This phase does NOT add new action types — it integrates pipe card context into existing actions (email, Slack, HTTP webhook, update fields).

</domain>

<decisions>
## Implementation Decisions

### Trigger Scope & Targeting
- Triggers support both specific phase targeting AND an "any phase" wildcard option
- Automations are scoped per-pipe only — cross-pipe automations are out of scope
- Configuration happens inside Baserow's existing automation builder — pipe triggers appear alongside existing triggers in the same UI
- Trigger payload includes from/to phase direction (origin and destination phases available as context)

### Loop Prevention
- Recursion depth cap of 3 levels (original trigger + 2 chained reactions)
- Fixed system-wide constant — not configurable per pipe
- When depth cap is hit: skip the trigger and log a visible warning in automation run history so admin can see it was blocked

### Card Context Payload
- Rich payload: all card fields, current phase, from/to phase, SLA status, assignee, card number
- "Update fields" action can modify the triggering card's own fields (loop prevention handles recursion)
- Card field values available as template variables in email/Slack/webhook actions (e.g., `{{card.name}}`, `{{phase.name}}`)
- Webhook action sends full card payload + event metadata in JSON body (no field picker)

### SLA Trigger Timing
- "Card Late" and "Card Expired" are separate trigger types (two distinct types, not one with filter)
- Each fires once only when first detected — never re-fires for the same breach
- If a card skips "late" and goes directly to "expired", both triggers fire in sequence (late then expired)
- SLA trigger payload includes: deadline datetime, breach datetime, time exceeded (duration)

### Claude's Discretion
- Signal/event dispatch mechanism between pipe transitions and automation engine
- Exact trigger type registration pattern within Baserow's automation registry
- PipeAutomationConfig join model schema
- Celery task structure for SLA automation dispatch
- Internal tracking of "already fired" state for once-only SLA triggers

</decisions>

<specifics>
## Specific Ideas

- Trigger types should be first-class nodes in Baserow's automation registry, not a separate system
- The "any phase" wildcard should feel native — like selecting "All" in a dropdown, not a special flag
- SLA timing data in payloads enables useful escalation templates like "Card #{{card.number}} is {{sla.time_exceeded}} past deadline"

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 05-automations*
*Context gathered: 2026-02-25*
