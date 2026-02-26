# Phase 7: Kanban View - Context

**Gathered:** 2026-02-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Users see all phases as columns with cards in each, can drag cards between phases (with rule enforcement), and see SLA status at a glance — the complete workflow experience is visible in one view. Depends on Phase 5 (Automations) and Phase 6 (Start Form). Covers requirements VIEW-01 through VIEW-05.

</domain>

<decisions>
## Implementation Decisions

### Board layout & columns
- Independent column scroll — each column has its own vertical scrollbar (Trello-style), keeping all column headers visible
- Column headers show: phase name + card count + SLA summary (e.g., "Analysis (12) — 3 late, 1 expired")
- Empty columns show subtle placeholder text ("No cards in this phase") with dashed border area acting as a clear drop target
- Horizontal scroll when many phases — columns keep a comfortable fixed width, board scrolls sideways

### Drag-drop interaction
- Drag only moves cards between columns (phase transitions), no within-column reordering
- Valid drop targets highlighted during drag — valid columns get subtle green border/glow, invalid stay normal or dim
- Invalid drop: card snaps back to original column with animation, toast error shows "Cannot move to [Phase]: [rule reason]"
- When transition requires filling fields (phase rules): inline modal pops up on drop, card stays in limbo until submitted or cancelled

### Card appearance & SLA badges
- Cards show: title, assignee avatar, SLA color indicator (dot), and comment count icon
- SLA indicator: small colored dot in top-right corner — green (on track), yellow (late), red (expired)
- Comment count: small speech bubble icon + number at bottom of card
- Assignee avatar is clickable — activates a quick filter for that assignee on the board

### Card preview & detail modal
- Hover on card shows a tooltip/popover preview with key field values, assignee, SLA status, comment count
- Click on card opens a side panel (slides in from right, board stays visible) — consistent with Baserow's row expand pattern
- Detail panel has unified activity timeline — comments, phase transitions, and field changes in one chronological feed (like GitHub issue timeline)
- Inline editing in the detail panel — click a field value to edit directly, no separate edit mode

### Claude's Discretion
- Loading skeleton design for board and cards
- Exact column widths and card spacing
- Hover preview delay timing and popover positioning
- Animation durations for drag, snap-back, and panel transitions
- WebSocket update strategy for real-time board refresh
- Filter/sort UI placement and controls (toolbar style)

</decisions>

<specifics>
## Specific Ideas

- Column headers with SLA summary give managers a dashboard-like overview without opening individual cards
- The avatar-click-to-filter pattern enables quick "show me my cards" without navigating to a filter panel
- Side panel (not centered modal) keeps the board visible so users maintain spatial context of where the card lives
- Unified timeline in detail panel follows GitHub's issue timeline pattern — all activity in one place

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 07-kanban-view*
*Context gathered: 2026-02-25*
