# Phase 8: Wire SLA Lifecycle - Context

**Gathered:** 2026-02-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Connect the SLA engine to actual card lifecycle events. SLA deadlines are initialized on card creation, reset on phase transitions, and frozen on terminal phases — making the SLA governance system fully functional end-to-end. Includes the Celery sweep task that flags late/expired cards and automation triggers (AUTO-03, AUTO-04) that fire on SLA breaches.

</domain>

<decisions>
## Implementation Decisions

### Deadline initialization
- Phase deadline = card `created_at` + phase lead time (always starts from creation time, no custom start)
- Pipe deadline = card `created_at` + fixed pipe-level duration (admin-configured, independent of phase lead times)
- All SLA calculations use business hours only (Work Calendar from SLA-05)
- When an admin changes SLAPolicy, recalculate deadlines for all existing cards in affected phases

### Phase transition behavior
- Moving a card to any non-terminal phase always resets the phase deadline (now + new phase's lead time)
- This applies to both forward and backward moves — no distinction
- Moving to a terminal/done phase freezes all SLA timers AND records total elapsed completion time
- Reopening a card (moving out of terminal phase) resumes pipe SLA timer from where it froze; phase SLA resets for the new phase
- Moving to a new phase clears the card's late/expired status — fresh start per phase

### SLA visual indicators
- Kanban board: color-coded badge on each card — green (on time), yellow (approaching), red (late or expired)
- Yellow threshold: badge turns yellow when 75% of allotted phase time has elapsed
- Late (phase SLA breached) uses yellow/orange. Expired (pipe SLA breached) uses red — two distinct severity levels
- Card detail panel shows full SLA timeline: current status badge, exact deadline datetime, time remaining, and history of phase transitions with timestamps

### Sweep task & automation triggers
- Celery sweep task runs every 5 minutes to check for late/expired cards
- AUTO-03 ("Card late") and AUTO-04 ("Card expired") fire once per breach — won't re-fire on subsequent sweep cycles for the same breach
- No grace period — trigger fires immediately on first detection
- Each phase is independent: if a card breaches SLA in phase A, gets moved, then breaches again in phase B, AUTO-03 fires again (once per phase breach)

### Claude's Discretion
- Exact badge component styling and positioning on card
- How to store SLA transition history (JSON field, separate model, etc.)
- Celery task implementation details (queue, retry logic)
- How to efficiently query cards approaching deadline for the sweep

</decisions>

<specifics>
## Specific Ideas

- Late vs expired should be visually distinguishable at a glance — different colors, not just different labels
- Card detail SLA timeline should feel like an audit trail — when did the card enter each phase, when did deadlines reset
- The sweep should be lightweight enough to run every 5 minutes without performance concerns

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 08-wire-sla-lifecycle*
*Context gathered: 2026-02-26*
