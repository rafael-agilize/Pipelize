---
phase: 11-websocket-event-handlers
plan: "01"
subsystem: frontend-realtime
tags: [websocket, realtime, kanban, vuex, animations]
dependency_graph:
  requires:
    - "web-frontend/modules/pipe/realtime.js (existing 4 handlers)"
    - "web-frontend/modules/pipe/store/kanban.js (existing mutations)"
    - "backend ws/signals.py (broadcasts all 10 event types)"
  provides:
    - "6 new WS event handlers covering all 10 event types"
    - "8 new Vuex mutations for real-time phase/comment state"
    - "TransitionGroup column enter/leave/move animations"
    - "Phase header flash animation on update"
    - "Drag conflict resolution on phase deletion"
    - "Live comment append in CardDetailPanel with dedup"
  affects:
    - "web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue"
    - "web-frontend/modules/pipe/components/kanban/PhaseColumn.vue"
    - "web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue"
tech_stack:
  added:
    - "lodash/debounce (already in project, now imported in realtime.js)"
  patterns:
    - "Vuex mutation-based real-time state: pendingComment, highlightedPhaseIds, deletedPhaseId"
    - "Vue TransitionGroup for CSS-driven column animations"
    - "Debounced WS handler (200ms) to batch rapid phases_reordered events"
    - "Comment deduplication via Array.some() before append"
key_files:
  created: []
  modified:
    - "web-frontend/modules/pipe/realtime.js"
    - "web-frontend/modules/pipe/store/kanban.js"
    - "web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue"
    - "web-frontend/modules/pipe/components/kanban/PhaseColumn.vue"
    - "web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue"
decisions:
  - "RELOCATE_CARDS_FROM_PHASE must commit before REMOVE_PHASE to avoid losing orphaned cards"
  - "highlightedPhaseIds uses plain object (not Set) for Vuex reactivity via object spread"
  - "phases_reordered debounced at 200ms to prevent jitter from rapid reorder events"
  - "card_restored falls back to first phase if current_phase_id not in local phases array"
  - "cols-wrapper uses display:contents so TransitionGroup tag=div does not break flex layout"
metrics:
  duration: "2 min"
  completed_date: "2026-02-27"
  tasks_completed: 2
  files_modified: 5
---

# Phase 11 Plan 01: WebSocket Event Handlers Summary

**One-liner:** 6 new WS handlers (phase CRUD, card restore, comments) with store mutations, TransitionGroup animations, and live comment append.

## What Was Built

Frontend WebSocket handling was extended from 4 to 10 event types, closing the real-time gap between backend broadcasts and kanban UI. The kanban board now reacts live to all phase and card operations performed by other users.

## Tasks Completed

### Task 1: Store mutations and state

Added to `web-frontend/modules/pipe/store/kanban.js`:

- 3 new state properties: `pendingComment`, `highlightedPhaseIds`, `deletedPhaseId`
- 8 new mutations:
  - `RELOCATE_CARDS_FROM_PHASE` — moves orphaned cards to fallback phase before deletion
  - `INCREMENT_CARD_COMMENT_COUNT` — increments badge count on any card in any stack
  - `SET_PENDING_COMMENT` / `CLEAR_PENDING_COMMENT` — relay new comments to open panels
  - `SET_PHASE_HIGHLIGHT` / `CLEAR_PHASE_HIGHLIGHT` — trigger header flash on update
  - `SET_DELETED_PHASE_ID` / `CLEAR_DELETED_PHASE_ID` — signal drag conflict detection
- Patched `ADD_CARD_TO_PHASE` and `MOVE_CARD_BETWEEN_PHASES` to default `comment_count ?? 0`

### Task 2: WS handlers and component updates

**realtime.js:**
- Added `import debounce from 'lodash/debounce'` and `debouncedReorder` (200ms)
- Added 6 new `registerEvent` calls: `phase_created`, `phase_updated`, `phase_deleted`, `phases_reordered`, `card_restored`, `comment_created`
- Patched `card_created` handler to default `comment_count` to 0

**PipeKanbanBoard.vue:**
- Wrapped `PhaseColumn` v-for in `<TransitionGroup name="phase-col" tag="div" class="kanban-board__cols-wrapper">`
- Added `deletedPhaseId` computed from store state
- Added watcher on `deletedPhaseId` that calls `cancelDrag()` + shows toast if drag was in progress
- Added CSS: `.phase-col-enter-active`, `.phase-col-leave-active`, `.phase-col-move`, `@keyframes columnSlideOut`, `.kanban-board__cols-wrapper { display: contents }`

**PhaseColumn.vue:**
- Added `isHighlighted` computed (`highlightedPhaseIds?.[phase.id]`)
- Bound `:class="{ 'phase-column__header--highlighted': isHighlighted }"` to header
- Added `.phase-column__header--highlighted` + `@keyframes headerFlash` CSS

**CardDetailPanel.vue:**
- Added `pendingComment` computed from store state
- Added watcher that appends comment if `val.cardId === cardId` and not duplicate, then clears pending

## Verification

| Check | Result |
|-------|--------|
| registerEvent count in realtime.js | 10 (pass) |
| New mutations in kanban.js | 8 (pass) |
| TransitionGroup in PipeKanbanBoard.vue | present (pass) |
| isHighlighted + headerFlash in PhaseColumn.vue | present (pass) |
| pendingComment watcher with dedup in CardDetailPanel.vue | present (pass) |

## Deviations from Plan

None — plan executed exactly as written.

## Commits

| Hash | Task | Description |
|------|------|-------------|
| 9f9165c70 | Task 1 | feat(11-01): add WS event support mutations and state to kanban store |
| 861482552 | Task 2 | feat(11-01): add 6 WS event handlers and component real-time updates |

## Self-Check

Checked files exist:
- `web-frontend/modules/pipe/realtime.js` — FOUND
- `web-frontend/modules/pipe/store/kanban.js` — FOUND
- `web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue` — FOUND
- `web-frontend/modules/pipe/components/kanban/PhaseColumn.vue` — FOUND
- `web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue` — FOUND

## Self-Check: PASSED
