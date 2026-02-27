# Phase 11: WebSocket Event Handlers - Context

**Gathered:** 2026-02-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Add frontend WebSocket handlers for 6 missing event types (phase_created, phase_updated, phase_deleted, phases_reordered, card_restored, comment_created) so the kanban board updates in real-time for all card and phase operations. Backend already broadcasts these events — only frontend handlers are missing.

</domain>

<decisions>
## Implementation Decisions

### Phase column updates
- New columns slide in smoothly at the correct position (animated insert)
- Deleted columns fade out, cards relocate to a fallback phase (not lost visually)
- Reordered columns animate to new positions (smooth slide)
- Updated columns (renamed/settings) get a subtle highlight flash on the header, then return to normal

### Card restore appearance
- Restored cards appear at the top of their original phase column
- If the original phase no longer exists, card falls back to the first phase
- Entry animation: slide-in only — no extra highlight effect
- No toast or notification to other users — card just appears in the column

### Comment notifications
- Comment count badge on the kanban card updates in real-time when new comments arrive
- If card detail panel is open, new comments live-append at the bottom of the thread
- No typing indicators — comments appear fully formed when submitted
- No sound or browser notifications — visual updates only

### Conflict edge cases
- Mid-drag on a deleted phase: cancel drag, card snaps back, brief message "Phase was removed"
- Card detail panel open when card is moved by someone else: phase indicator updates live, panel stays open
- User editing a field when card is updated via WS: don't interrupt — queue WS updates, apply when user saves/cancels
- Rapid successive events (e.g., bulk reorder): batch with ~200ms debounce, apply as one update

### Claude's Discretion
- Exact animation durations and easing functions
- Debounce window tuning (200ms suggested but adjustable)
- Fallback behavior for any edge cases not covered above
- CSS transition implementation details

</decisions>

<specifics>
## Specific Ideas

- Animations should feel smooth and intentional — consistent with the existing drag-drop behavior on the kanban board
- Column lifecycle animations (insert, delete, reorder) should use the same motion language
- The "Phase was removed" message during drag conflict should be brief and non-blocking (e.g., inline toast that auto-dismisses)

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 11-websocket-event-handlers*
*Context gathered: 2026-02-27*
