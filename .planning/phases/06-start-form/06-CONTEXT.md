# Phase 6: Start Form - Context

**Gathered:** 2026-02-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Users and external guests can submit a Start Form to create a card in the first phase of a pipe. The form captures initial required data and the card enters phase rules validation immediately. Admin configures which fields appear and can share a public link for guest access. Creating cards through other means (direct creation, API) and form analytics are out of scope.

</domain>

<decisions>
## Implementation Decisions

### Form Configuration UX
- Checkbox list of all pipe fields with on/off toggles — admin selects which fields appear
- Custom drag-to-reorder for form field order (independent from pipe field order)
- Required/optional inherits from the pipe field settings — no per-form override
- Admin can set a custom form title and optional description text at the top

### Public Link & Guest Experience
- Clean standalone page with minimal Baserow branding ("Powered by Baserow" footer)
- No app navigation or chrome — just form title, description, and fields
- Admin can toggle the public link on/off at any time (disabled link shows "form unavailable")
- URL uses a random token only (e.g., `/form/abc123xyz`) — no human-readable slug
- Anti-spam via server-side rate limiting per IP only — no CAPTCHA for v1

### Form Presentation & Layout
- Single scrollable page — all fields visible at once, no multi-step wizard
- Field labels show the field name plus optional admin-configured help text (muted text below label)
- Each pipe field type maps to its natural form input (text→input, single-select→dropdown, date→date picker, etc.)
- Form is centered on the page with a comfortable max-width (~600px) for good readability on desktop and mobile

### Submission Behavior
- On success: form is replaced by a confirmation message ("Your submission was received")
- Confirmation page includes a "Submit another response" link that resets the form
- Validation errors shown inline per field (red border + error message below the field)
- Logged-in users can access the form via a button in the pipe UI (e.g., "New card via form") — opens in modal or side panel

### Claude's Discretion
- Loading states and skeleton design
- Exact spacing, typography, and visual polish
- Error state handling for network/server failures
- Field type-to-input mapping details for edge cases
- Form modal/panel implementation for in-app access

</decisions>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches. The form should feel clean and simple, following Baserow's existing design language.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 06-start-form*
*Context gathered: 2026-02-25*
