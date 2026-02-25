# Phase 4: Phase Rules - Context

**Gathered:** 2026-02-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Cards cannot move to the next phase if required fields are empty — the system blocks the transition at the API level and shows clear validation errors to the user. Admins can define required fields per phase and configure conditional field visibility based on current phase. Covers RULE-01 through RULE-04.

</domain>

<decisions>
## Implementation Decisions

### Rule Configuration UX
- Phase settings panel: gear icon on each phase opens a side panel where admin toggles fields as required
- Toggle switches per field — list all pipe fields with on/off toggles for "Required" and "Visible"
- Subtle badge/icon (shield or lock) on the phase header when rules are configured
- Only user-editable fields can be marked as required — auto-generated and read-only fields excluded
- Only pipe admins can configure phase rules
- No rule copying between phases — each phase configured independently
- No preview or explanation in the settings panel — toggles are self-explanatory
- Existing cards are not retroactively flagged — rules enforced only on next move attempt

### Validation Feedback
- Modal with checklist pops up when a card transition is blocked
- Modal shows the missing required fields with inline input widgets — user can fill them right there
- Auto-move: once all required fields are filled in the modal, the card moves automatically without a second confirmation
- API error response includes structured data: field IDs, field names, and human-readable messages so the frontend can highlight specific fields

### Conditional Field Visibility
- Fields configured as "not visible" in a phase are hidden entirely from the card detail view
- Configured in the same settings panel as required fields — "Visible" toggle alongside "Required" toggle per field
- All fields are visible by default — admin explicitly hides fields
- A hidden field cannot be marked as required — the "Required" toggle is disabled/grayed out when "Visible" is off (prevents contradictions)

### Rule Enforcement Scope
- Direction is configurable per phase: admin can choose whether exit rules apply to forward-only or any direction
- Same enforcement everywhere — rules are validated at the API level, so kanban drag-drop, API calls, and any other trigger hit the same validation
- No admin overrides — rules are absolute; if fields are missing, the card cannot move
- Cards must pass through each phase's exit rules — no skipping phases (moving from Phase 1 to Phase 3 requires satisfying Phase 1 and Phase 2 exit rules)

### Claude's Discretion
- Exact layout and styling of the phase settings panel
- Icon choice for the phase rules indicator
- Animation/transition behavior for the validation modal
- How inline field widgets render in the modal vs card detail

</decisions>

<specifics>
## Specific Ideas

- Settings panel should have two columns of toggles per field row: "Visible" and "Required"
- The validation modal should feel actionable — user fixes and moves in one flow, no back-and-forth
- The auto-move after filling fields should feel immediate and satisfying

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 04-phase-rules*
*Context gathered: 2026-02-25*
