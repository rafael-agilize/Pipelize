# Phase 12: Admin Configuration UI - Context

**Gathered:** 2026-02-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Build frontend UI for admins to configure WorkCalendar, SLAPolicy, StartForm, and PhaseRule settings. All backend models and APIs already exist — this phase adds the admin-facing configuration panels so no API-only configuration is required.

</domain>

<decisions>
## Implementation Decisions

### Settings panel structure
- Settings modal accessed from a gear icon on the kanban board header
- Fixed tabs always visible: Calendar, SLA, Start Form
- Auto-save on change with inline feedback (toast or checkmark)
- Phase Rules are NOT in the pipe settings modal — they live in the phase column menu

### Work Calendar editing
- Each working day shows a row with a toggle checkbox + start/end time pickers (e.g., 08:00–18:00)
- Unchecked days are grayed out with no time pickers shown
- Holidays managed as a simple list: name + date picker, add/remove buttons, no recurring logic
- No summary/preview of effective working hours — keep it simple

### SLA Policy configuration
- Table layout listing each phase with columns for "Phase time limit" and "Total pipe time limit"
- Numeric input + unit dropdown with business hours (bh) and business days (bd) as options
- Phases without SLA limits show a subtle "No limit set" badge to highlight coverage gaps
- Clearing an SLA field auto-saves without confirmation — consistent with auto-save pattern

### Start Form configuration
- Drag-and-drop field list: available fields on left, selected/ordered fields on right
- Toggle "required" per selected field
- No live preview in settings — admin uses the share link to see the actual form

### Phase Rule management
- Accessed from the phase column kebab menu → "Manage Rules"
- Opens a focused modal for that specific phase's rules
- Rules displayed as ordered summary cards: condition summary, action, order number
- Drag to reorder rules
- Click card to expand inline for editing (condition builder + action picker)
- "Add rule" creates a new expanded card at the bottom
- No nested modals — inline expansion only

### Claude's Discretion
- Exact layout spacing and typography within the settings modal
- Loading states and error handling
- Empty state illustrations/messages for unconfigured tabs
- Condition builder UI details for phase rules

</decisions>

<specifics>
## Specific Ideas

- Start Form field selector should feel like Typeform/Jotform form builders — drag fields in, reorder, toggle required
- Phase Rule cards should show a readable summary of the condition (not raw JSON) so admins can scan rules quickly

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 12-admin-configuration-ui*
*Context gathered: 2026-02-27*
