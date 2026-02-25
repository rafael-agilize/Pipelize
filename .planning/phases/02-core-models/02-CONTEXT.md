# Phase 2: Core Models - Context

**Gathered:** 2026-02-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Users can create, view, edit, move, and delete cards through phases — with a complete audit trail — and workspace exports include pipe data and permissions enforce pipe-scoped operations. This phase builds the core data models (Phase, Card, CardPhaseHistory), handlers, REST APIs, WebSocket signals, permissions, and export/import for the pipe application type.

</domain>

<decisions>
## Implementation Decisions

### Card data structure
- Single JSONField stores all field values as key-value pairs (field_id → value)
- Per-pipe sequential card numbering (#1, #2...) — numbers are never reused after deletion
- Minimal system fields only: created_at, updated_at, created_by, current_phase
- First field in the pipe's field definition is used as the card's display name in lists and boards

### Phase lifecycle
- New pipes start with three default phases: "To Do", "In Progress", "Done"
- Users can rename, reorder, and delete phases
- Deletion is blocked if the phase still contains cards — user must move or delete cards first
- One phase per pipe can be marked as the "done" phase (boolean flag) — cards in that phase are considered completed

### Audit trail
- All card mutations are recorded: phase moves, field edits, comments, deletions, restores
- Append-only model — no update or delete methods on the audit model
- Each entry stores: who (user), when (timestamp), what action (event type), which card, plus relevant metadata (e.g., from_phase/to_phase for moves)
- No full before/after snapshots — event + metadata only
- Audit trail is visible to all pipe members (anyone with card access can see history)

### Card interactions
- When a card moves to a different phase, it appears at the top of the destination phase's card list
- Soft-delete uses Baserow's existing trash system — cards behave like trashed rows with existing retention
- Comment threading is one level deep: top-level comments + direct replies, no nested replies
- Filter and sort reuse Baserow's existing table filter/sort system — same operators, same UX patterns

### Claude's Discretion
- Exact JSONField schema structure and validation
- WebSocket signal design and payload format
- Export/import serialization format details
- API endpoint naming and URL structure
- OrderableMixin implementation for phase reordering
- select_for_update locking strategy for card transitions

</decisions>

<specifics>
## Specific Ideas

- Card numbering follows Baserow's existing primary field pattern — the first field acts as the display identifier
- Trash integration should match how Baserow handles trashed table rows (same UX, same restoration flow)
- Filter/sort should feel identical to the table view experience — users shouldn't learn a new system

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 02-core-models*
*Context gathered: 2026-02-25*
