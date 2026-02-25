# Phase 1: Foundation - Context

**Gathered:** 2026-02-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Install the contrib/pipe app into Baserow and register five new field types (currency, CPF, CNPJ, assignee_select, connector) so that every downstream phase can reference them without further work. Users can create, configure, duplicate, and delete Pipe applications within a workspace and see them in the sidebar.

</domain>

<decisions>
## Implementation Decisions

### Pipe app identity
- Same visual style as Database apps (color scheme, sidebar weight) but with a distinct icon
- Creation flow: inline in sidebar — click '+', type name, pipe appears immediately (same as Database)
- Settings: right-click pipe in sidebar → 'Settings' opens a modal with name, icon, description
- New pipes start completely empty — no default phases pre-created

### Currency field behavior
- Currency is fixed per field (all cells share the same currency) — configured when creating the field
- Supported currencies at launch: BRL, USD, EUR only
- Locale-aware automatic formatting: BRL → R$ 1.234,56 / USD → $1,234.56 / EUR → €1.234,56
- Always 2 decimal places — no configurable precision

### CPF/CNPJ validation UX
- Auto-format on blur: user types raw digits, field formats to 000.000.000-00 (CPF) or 00.000.000/0001-00 (CNPJ) when they leave the cell
- Validation errors shown inline under the cell: "Invalid CPF — check digit mismatch"
- Accept both formatted and raw paste — strip dots/dashes, validate raw digits
- Allow saving invalid values with visual warning — non-blocking data entry, user can fix later

### Assignee select field
- Claude's Discretion — follow existing Baserow patterns for member selection fields

### Connector field design
- Links to both Database table rows AND Pipe cards (cross-app connectivity)
- Selection UI: dropdown with search bar — click cell, type to filter matching records
- Multiple links per cell (one-to-many) — like Baserow's existing link_row field
- Linked records display as colored chips/tags showing the primary field value

### Claude's Discretion
- Assignee select field implementation details (follow Baserow patterns)
- Exact icon choice for the Pipe application type
- Migration strategy and dependency pinning
- Test suite structure for new field types

</decisions>

<specifics>
## Specific Ideas

- Pipe creation should feel identical to Database creation — same click flow, same sidebar behavior
- Currency formatting must respect the currency's locale conventions, not the user's browser locale
- CPF/CNPJ fields should be forgiving on input — users paste from various sources with inconsistent formatting
- Connector field chips should make it obvious whether a link points to a Database row or a Pipe card

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-foundation*
*Context gathered: 2026-02-25*
