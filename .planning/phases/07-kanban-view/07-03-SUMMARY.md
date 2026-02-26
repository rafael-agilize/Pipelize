---
phase: 07-kanban-view
plan: "03"
subsystem: frontend-kanban
tags: [kanban, frontend, tippy, popover, side-panel, inline-editing, timeline, modal, phase-rules]
dependency_graph:
  requires:
    - "07-02: PipeKanbanBoard, PhaseColumn, PipeCardItem, services/kanban.js"
  provides:
    - CardPreviewPopover component with tippy.js hover integration
    - CardDetailPanel side panel with inline field editing
    - CardDetailTimeline unified activity feed (history + comments)
    - RuleFillModal for blocked phase transitions
  affects:
    - web-frontend/modules/pipe/components/kanban/PipeCardItem.vue
    - web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
    - web-frontend/modules/pipe/services/kanban.js
    - web-frontend/modules/pipe/locales/en.json
tech_stack:
  added:
    - tippy.js (^6.3.7, already installed) — hover popover with 500ms delay and drag suppression
  patterns:
    - tippy.js tippy() in mounted() with content from $refs, onShow guard returns false during drag
    - KanbanService(this.$client) in Vue components for API calls (matches core component pattern)
    - Optimistic local update + Vuex commit for inline field editing
    - Fixed-position panel with CSS transform slide-in animation
    - Merged timeline from two data sources sorted by timestamp descending
key_files:
  created:
    - web-frontend/modules/pipe/components/kanban/CardPreviewPopover.vue
    - web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue
    - web-frontend/modules/pipe/components/kanban/CardDetailTimeline.vue
    - web-frontend/modules/pipe/components/kanban/RuleFillModal.vue
  modified:
    - web-frontend/modules/pipe/components/kanban/PipeCardItem.vue
    - web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
    - web-frontend/modules/pipe/services/kanban.js
    - web-frontend/modules/pipe/locales/en.json
decisions:
  - "[07-03]: tippy.js content uses () => $refs.previewPopover.$el — function form ensures fresh DOM reference after each render"
  - "[07-03]: CardPreviewPopover hidden via CSS display:none — rendered in DOM but invisible, so tippy can access the $el without mount/unmount lifecycle issues"
  - "[07-03]: KanbanService(this.$client) in CardDetailPanel and RuleFillModal — matches core component pattern (not $store.$kanbanService); $client is available as Vue instance property"
  - "[07-03]: Optimistic local update in saveField then Vuex commit UPDATE_CARD — pessimistic would cause flicker on fast networks; reverts on API failure"
  - "[07-03]: cancelDrag() called BEFORE ruleFillData is set (Pitfall 4) — drag cleanup must precede modal to avoid cursor/event conflicts"
  - "[07-03]: RuleFillModal z-index 200 > CardDetailPanel z-index 100 — modal must render above panel"
  - "[07-03]: mergedTimeline sorts descending (newest first) — matches GitHub issue timeline convention per CONTEXT.md"
  - "[07-03]: UPDATE_CARD mutation takes { card } not { cardId, data } — board sync uses full spread of card.data"
metrics:
  duration: 6 min
  tasks_completed: 3
  files_created: 4
  files_modified: 4
  completed_date: "2026-02-26"
---

# Phase 7 Plan 3: Card Interactions Summary

**One-liner:** Hover preview popover, slide-in detail panel with inline editing, unified timeline, and rule-fill modal for blocked drag transitions.

## What Was Built

### Hover Preview (CardPreviewPopover + PipeCardItem)
- **`CardPreviewPopover.vue`** (80 lines): Compact card summary — title, up to 5 key field values, assignee with avatar initials, SLA badge+label, comment count. No data fetching — uses card object from board store.
- **`PipeCardItem.vue`** updated: tippy.js instance created in `mounted()` with 500ms delay, placement right, interactive mode. `onShow` callback returns `false` when `getDraggingCard !== null` (Pitfall 7 drag suppression). Custom `card-preview` tippy theme via non-scoped global CSS.

### Card Detail Panel (CardDetailPanel + CardDetailTimeline)
- **`CardDetailTimeline.vue`** (230 lines): Unified activity feed — merges `history[]` and `comments[]` into single list sorted descending by timestamp. History entries show event-type icon + user + summary. Comment entries show message content (handles plain string and rich text JSON formats), nested replies, reply form, submit via Ctrl+Enter. Add-comment form at top of timeline emits `add-comment`/`add-reply` events.
- **`CardDetailPanel.vue`** (350 lines): Fixed-position side panel (width 420px, right:0, height:100vh) with CSS `transform: translateX(100%)` → `translateX(0)` slide-in animation on `isOpen`. Loads card detail, history, and comments in parallel via `Promise.all`. Fields rendered as editable label-value grid: click field → input appears → blur/Enter saves via `updateCard` service + `UPDATE_CARD` Vuex commit (optimistic update with rollback on failure). Phase badge shows current phase. SLA section shows status + deadline.
- **`services/kanban.js`** updated: added `fetchCardDetail`, `updateCard`, `fetchCardHistory`, `fetchCardComments`, `createCardComment`.
- **`PipeKanbanBoard.vue`** updated: `selectedCardId` state, `CardDetailPanel` rendered with `v-if`, card click (non-drag mouseup) sets `selectedCardId = card.id`.

### Rule Fill Modal (RuleFillModal)
- **`RuleFillModal.vue`** (150 lines): Centered modal overlay (z-index 200). Renders one text input per missing field with field name, rule violation message, and validation. Submit: PATCH card fields first, then POST move; on success commits `MOVE_CARD_BETWEEN_PHASES` and emits `moved`. On `ERROR_PHASE_RULE_VIOLATION` from move: shows remaining field errors inline. Cancel closes without board change (card already snapped back before modal opens).
- **`PipeKanbanBoard.vue`** updated: `ruleFillData` state, `RuleFillModal` with `v-if`. `ERROR_PHASE_RULE_VIOLATION` catch sets `ruleFillData` (after `cancelDrag()` — Pitfall 4 compliant). Phase name resolved from `this.phases` array.

### i18n
- **`locales/en.json`** updated: `detail.*` keys for panel, `timeline.*` keys for history events, `ruleModal.*` keys for modal.

## Deviations from Plan

None - plan executed exactly as written.

The plan's approach for `CardDetailPanel` to use `this.$store.$kanbanService` was adapted to use `KanbanService(this.$client)` directly — matching the existing core component pattern (e.g. `TwoFactorAuthService(this.$client)`) and avoiding need for a custom store property injection.

## Self-Check: PASSED
