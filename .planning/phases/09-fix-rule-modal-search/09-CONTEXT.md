# Phase 9: Fix Rule Modal & Search - Context

**Gathered:** 2026-02-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Fix two integration gaps: (1) the rule violation modal doesn't display required fields due to a frontend/backend key mismatch, and (2) kanban search doesn't return matching cards. This phase closes remaining gaps from the v1.0 audit — no new features, only fixing broken behavior in existing rule enforcement and search.

</domain>

<decisions>
## Implementation Decisions

### Rule modal interaction
- Inline editing in the modal — each required field renders its editor (text input, dropdown, etc.) directly in the modal
- Only show fields that are required AND currently empty — not all required fields
- After filling fields, user clicks a "Move card" confirm button (not auto-move)
- If user cancels the modal, any field values already entered are saved to the card (partial save)
- Modal remembers the intended target phase — after clicking Move, card goes to the correct column automatically

### Search behavior
- Real-time filtering with debounce (300ms) as user types
- Search matches against card title AND text-type field values (not just title)
- Case-insensitive contains matching ("mar" matches "Marketing", "March report")
- Non-matching cards are hidden entirely — phases with no matches show empty columns

### Validation feedback
- Field-level specific messages — "Fill in: Valor do contrato, Responsavel" naming each missing field
- Inline validation per field — red highlight/message below each empty required field
- Validation triggers on blur (when user leaves a field)
- "Move card" button is disabled (greyed out) until all required fields have valid values

### Drag-and-drop UX
- On blocked drag: card snaps back to original position + rule violation modal opens immediately
- After successful move from modal: card animates smoothly to the target column
- Drop zone hints: when dragging over a column with rules, show a subtle visual indicator (icon or border color) that rules will apply

### Claude's Discretion
- Exact animation timing and easing
- Drop zone indicator design (icon choice, color)
- Loading state while move is processing
- Modal layout and spacing

</decisions>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches. The key fix is resolving the frontend/backend key mismatch so field data flows correctly to the modal.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 09-fix-rule-modal-search*
*Context gathered: 2026-02-26*
