# Phase 3: SLA Governance - Context

**Gathered:** 2026-02-25
**Status:** Ready for planning

<domain>
## Phase Boundary

The system automatically tracks whether cards are within their time limits and marks them late or expired — using business-hours-only calculation that correctly handles weekends, Brazilian public holidays, and DST transitions. Admins configure SLA time limits and work calendars per pipe. Cards display visual status indicators in card detail.

</domain>

<decisions>
## Implementation Decisions

### SLA Configuration UX
- Time limits expressed in **business hours** (e.g., 8h, 24h) — not business days
- SLA configuration lives in a **dedicated section inside pipe settings page** — not inline on the board
- Both per-phase limits and pipe-wide end-to-end limit are **optional** — admin can set either, both, or neither
- No visual preview of what the hours translate to in real time — just the input field

### Work Calendar Setup
- Work Calendar is **per-pipe** — no shared calendars across pipes
- Brazilian public holidays **pre-loaded** using a holidays library; admin can add/remove custom holidays (e.g., municipal holidays)
- Business hours configured as **one start time and one end time** applied to all working days (e.g., 09:00–18:00)
- Working days are **configurable** via day-of-week checkboxes, defaulting to Mon–Fri

### Late/Expired Indicators
- SLA status indicators appear in **card detail only** — board view stays clean
- Indicator shows a **colored badge + time remaining/overdue** text (e.g., "4h remaining" or "2h overdue")
- Three states only: **green** (on-time), **yellow** (late — phase limit exceeded), **red** (expired — pipe limit exceeded)
- No warning/approaching threshold state
- When a card is both late and expired, **expired (red) takes priority**

### Edge Case Behavior
- When admin changes SLA limits, **recalculate all in-progress cards** retroactively — config always reflects reality
- When a card is moved backward to a previous phase, **reset the phase timer** — treat re-entry as a fresh start
- SLA tracking **stops when a card reaches the done/terminal phase** — final status is frozen
- If a phase has no time limit configured, **no phase-level SLA applies** but the pipe-wide timer keeps running — cards can't be "late" in that phase but can still become "expired" overall

### Claude's Discretion
- Exact layout and styling of the SLA section in pipe settings
- Badge component design and positioning within card detail
- Time formatting details (relative vs absolute time display)
- Error handling for invalid configurations
- Celery task scheduling internals and queue management

</decisions>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-sla-governance*
*Context gathered: 2026-02-25*
