---
phase: 07-kanban-view
verified: 2026-02-26T22:15:00Z
status: passed
score: 21/21 must-haves verified
re_verification:
  previous_status: passed
  previous_score: 15/15
  gaps_closed: []
  gaps_remaining: []
  regressions: []
gaps: []
human_verification:
  - test: "Drag a card from one column to another on the live board"
    expected: "Card moves, board updates, no snap-back; attempting an invalid move triggers RuleFillModal or toast"
    why_human: "Drag-drop engine uses DOM events and mouse coordinates — cannot verify interaction in grep/static analysis"
  - test: "Hover over a card for 500ms"
    expected: "CardPreviewPopover appears via tippy.js with card title, fields, SLA badge, comment count; popover content is visible (not hidden by scoped CSS)"
    why_human: "tippy.js requires a real browser; the onShow suppression during drag and the global CSS override (display:block) are also runtime behaviors"
  - test: "Click on a card (without dragging)"
    expected: "CardDetailPanel slides in from the right; board stays visible behind it"
    why_human: "CSS transform animation and panel positioning require visual inspection"
  - test: "Edit a field inline in the detail panel, blur/Enter to save"
    expected: "Field value updates via PATCH; board card in the corresponding column also reflects the new value"
    why_human: "Optimistic update + Vuex sync requires runtime interaction to confirm round-trip"
  - test: "Type in the filter search box"
    expected: "Board re-fetches with ?search= param; columns update to show only matching cards"
    why_human: "The search key flows through URLSearchParams — visual confirmation of filtered results requires a live board"
  - test: "Real-time update: create or move a card in another session"
    expected: "Board column updates without page refresh"
    why_human: "WebSocket event flow requires two simultaneous sessions"
---

# Phase 7: Kanban View Verification Report

**Phase Goal:** Kanban board view with drag-drop phase transitions, card interactions, and filtering
**Verified:** 2026-02-26T22:15:00Z
**Status:** passed
**Re-verification:** Yes — full re-verification (all four plan waves executed; previous verification pre-dated plan 04 UAT fixes)

## Goal Achievement

### Observable Truths

All 21 must-haves sourced from the four plan waves (07-01 through 07-04) are verified against the actual codebase.

| #  | Truth | Status | Evidence |
|----|-------|--------|----------|
| 1  | GET /api/pipe/{pipe_id}/kanban/ returns all phases with cards grouped by phase | VERIFIED | `PipeKanbanBoardView.get()` iterates phases, builds result dict, returns via `KanbanBoardSerializer` (views.py lines 130-161) |
| 2  | Each phase in the response includes count, late_count, and expired_count | VERIFIED | `KanbanColumnSerializer` fields: count, late_count, expired_count; view populates per phase |
| 3  | Kanban endpoint supports filter__field_* and order_by query params | VERIFIED | filter translation loop (views.py lines 99-104), order_by validation (lines 112-116) |
| 4  | Per-phase pagination via offset parameter | VERIFIED | `phase_qs.order_by(sort_field)[offset:offset+limit]` with `total = phase_qs.count()` (lines 134-135) |
| 5  | Composite index on (current_phase, trashed) exists | VERIFIED | `models.Index(fields=["current_phase", "trashed"], name="pipe_card_kanban_idx")` in models.py:111; migration `0014_card_kanban_sla_index.py` confirmed |
| 6  | User sees a kanban board with one column per phase | VERIFIED | `PipeKanbanBoard.vue` renders `PhaseColumn` for each phase in `$store.getters['pipe/kanban/getPhases']` |
| 7  | User can drag a card between phase columns (API-confirmed, not optimistic) | VERIFIED | `stopDrag` action awaits `KanbanService.moveCard()`, commits `MOVE_CARD_BETWEEN_PHASES` only on success; `GroupTaskQueue` serializes concurrent drags |
| 8  | Cards display SLA indicators (green/yellow/red dot) | VERIFIED | `SLABadge.vue` renders 8px colored dot for on_time/on_track/late/expired; used in `PipeCardItem.vue:13` |
| 9  | Filter bar updates the board | VERIFIED | `KanbanFilterBar.vue` debounces input, dispatches `pipe/kanban/applyFilters` which calls `fetchBoard`; search key sent as `URLSearchParams` entry |
| 10 | Board reflects real-time updates via WebSocket | VERIFIED | `realtime.js` registers 4 event handlers (`card_phase_changed`, `card_created`, `card_updated`, `card_deleted`) committing to `pipe/kanban/*` mutations |
| 11 | Invalid drag drops show toast error; rule violations show RuleFillModal | VERIFIED | `onMouseUp` error handler in `PipeKanbanBoard.vue:236-262`: non-rule errors dispatch `toast/error`; `ERROR_PHASE_RULE_VIOLATION` sets `ruleFillData` after `cancelDrag()` (Pitfall 4 honored) |
| 12 | Hover on card shows preview popover | VERIFIED | `PipeCardItem.vue` mounts tippy.js with 500ms delay, `content: () => $refs.previewPopover?.$el`; `onShow` returns false during drag (Pitfall 7) |
| 13 | Popover content visible when tippy moves element to document.body | VERIFIED | Global CSS block in `PipeCardItem.vue:244` — `.tippy-box[data-theme~='card-preview'] .pipe-card__popover-content { display: block; }` overrides scoped display:none |
| 14 | Click on card opens slide-in detail panel | VERIFIED | `PipeKanbanBoard.vue:221` sets `selectedCardId = card.id` on non-drag mouseup; `CardDetailPanel` rendered with `v-if="selectedCardId"` |
| 15 | Detail panel has inline editing | VERIFIED | `CardDetailPanel.vue` sets `editingField` on click, shows input at `v-if="editingField === fieldKey"`, `saveField()` calls `updateCard` + commits `pipe/kanban/UPDATE_CARD` |
| 16 | RuleFillModal fills required fields and completes blocked move | VERIFIED | `RuleFillModal.vue` PATCHes card fields via `updateCard`, then POSTs move via `moveCard`, commits `MOVE_CARD_BETWEEN_PHASES` on success |
| 17 | All card-level API calls use correct /pipe/pipe/cards/ URL prefix | VERIFIED | 6 occurrences of `/pipe/pipe/cards/` in `services/kanban.js`; no bare `/pipe/cards/` without double prefix found |
| 18 | Search input filters cards by title via backend search param | VERIFIED | `KanbanFilterBar` sends `filters['search'] = term`; `fetchBoard` appends all filter keys via `URLSearchParams`; backend reads `request.GET.get("search")` and applies `data__title__icontains` (views.py:107-109) |
| 19 | Hovering on card shows preview popover with key fields, assignee, SLA, comment count | VERIFIED | `CardPreviewPopover.vue` (236 lines): renders title, up to 5 previewFields, assignee with initials, SLABadge, comment count |
| 20 | Clicking card opens side panel with full detail and unified timeline | VERIFIED | `CardDetailPanel.vue` (611 lines): parallel fetch of card/history/comments, inline fields, `CardDetailTimeline` component |
| 21 | Unified activity timeline shows comments, phase transitions, and field changes | VERIFIED | `CardDetailTimeline.vue` (472 lines): merges history and comments sorted by timestamp, add-comment form, nested reply support |

**Score:** 21/21 truths verified

### Required Artifacts

| Artifact | Expected | Lines | Status | Details |
|----------|----------|-------|--------|---------|
| `backend/src/baserow/contrib/pipe/api/kanban/views.py` | PipeKanbanBoardView API endpoint | 162 | VERIFIED | Full implementation with search, filter, sort, SLA graceful degradation |
| `backend/src/baserow/contrib/pipe/api/kanban/serializers.py` | KanbanCardSerializer, KanbanColumnSerializer, KanbanBoardSerializer | 72 | VERIFIED | All 3 serializer classes confirmed |
| `backend/tests/baserow/contrib/pipe/api/kanban/test_kanban_views.py` | Test coverage (min 100 lines) | 280 | VERIFIED | 11 test functions |
| `web-frontend/modules/pipe/services/kanban.js` | API service with correct URL prefix | 46 | VERIFIED | 8 methods, all card-level using /pipe/pipe/cards/ |
| `web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue` | Root kanban board (min 100 lines) | 388 | VERIFIED | Drag engine, filter bar, detail panel, rule modal |
| `web-frontend/modules/pipe/components/kanban/PhaseColumn.vue` | Single column with drag/drop (min 150 lines) | 239 | VERIFIED | Drop-valid/drop-source CSS states, InfiniteScroll, SLA summary header |
| `web-frontend/modules/pipe/store/kanban.js` | Vuex module (min 200 lines) | 254 | VERIFIED | 5 state fields, 4 getters, 13 mutations, 5 actions, GroupTaskQueue |
| `web-frontend/modules/pipe/realtime.js` | WebSocket handlers | 28 | VERIFIED* | All 4 required event handlers present and wired; under plan estimate of 40 but functionally complete |
| `web-frontend/modules/pipe/components/kanban/CardPreviewPopover.vue` | Hover popover (min 50 lines) | 236 | VERIFIED | Card summary: title, up to 5 fields, assignee, SLA badge, comment count |
| `web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue` | Side panel with inline editing (min 150 lines) | 611 | VERIFIED | Fixed-position panel, parallel fetch, inline field editing, timeline |
| `web-frontend/modules/pipe/components/kanban/CardDetailTimeline.vue` | Unified activity feed (min 80 lines) | 472 | VERIFIED | Merged history+comments sorted descending, reply form, add-comment form |
| `web-frontend/modules/pipe/components/kanban/RuleFillModal.vue` | Rule-fill modal (min 60 lines) | 375 | VERIFIED | PATCH+POST submit flow, ERROR_PHASE_RULE_VIOLATION re-display, cancel |
| `web-frontend/modules/pipe/components/kanban/SLABadge.vue` | Color-coded SLA dot | 57 | VERIFIED | 8px circle, green/yellow/red, v-if guards null status |
| `web-frontend/modules/pipe/components/kanban/KanbanFilterBar.vue` | Filter/sort toolbar | 128 | VERIFIED | Debounced search, sort dropdown, dispatches applyFilters |
| `web-frontend/modules/pipe/pages/pipe/[pipeId].vue` | Board page with WebSocket | 32 | VERIFIED | Renders PipeKanbanBoard, subscribes/unsubscribes WebSocket on mount/unmount |
| `web-frontend/modules/pipe/applicationTypes.js` | PipeApplicationType.select() navigates to board | 47 | VERIFIED | `select(application, { $router })` pushes to `pipe-board` route |

*realtime.js is 28 lines vs plan estimate of 40 — all 4 specified handlers are present and wired. Not a functional gap.

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `api/kanban/views.py` | `pipe/models.py` | Per-phase card query on `base_card_qs.filter(current_phase=phase)` | WIRED | Manual iteration per phase; plan's Prefetch note was overridden by task description's explicit manual approach |
| `api/urls.py` | `api/kanban/urls.py` | `include("baserow.contrib.pipe.api.kanban.urls")` | WIRED | Confirmed at api/urls.py:30 |
| `store/kanban.js` | `services/kanban.js` | `KanbanService($client).fetchBoard/moveCard/fetchMoreForPhase` | WIRED | store/kanban.js lines 144, 185, 220 |
| `realtime.js` | `store/kanban.js` | `store.commit('pipe/kanban/...')` | WIRED | All 4 handlers commit to `pipe/kanban/*` namespace |
| `plugin.js` | `store/kanban.js` | `$store.registerModuleNuxtSafe('pipe/kanban', kanbanStore)` | WIRED | plugin.js line 28 |
| `plugin.js` | `realtime.js` | `registerRealtimeEvents(nuxtApp.$realtime)` | WIRED | plugin.js lines 10, 33 |
| `PipeCardItem.vue` | `CardPreviewPopover.vue` | `tippy($el, { content: () => $refs.previewPopover?.$el })` | WIRED | PipeCardItem.vue lines 96-111; drag suppression via `onShow` guard |
| `PipeCardItem.vue` | `document.body` | Global CSS `.tippy-box[data-theme~='card-preview'] .pipe-card__popover-content { display: block }` | WIRED | PipeCardItem.vue lines 224-246 (global style block) |
| `PipeKanbanBoard.vue` | `CardDetailPanel.vue` | `v-if="selectedCardId"`, set on non-drag mouseup | WIRED | PipeKanbanBoard.vue lines 50-55, 221 |
| `CardDetailPanel.vue` | `/api/pipe/pipe/cards/{id}/` | `Promise.all([fetchCardDetail, fetchCardHistory, fetchCardComments])` | WIRED | CardDetailPanel.vue lines 216-220 via `KanbanService(this.$client)` |
| `KanbanFilterBar.vue` | `backend ?search=` | `filters['search'] = term` → `URLSearchParams.append('search', term)` → `data__title__icontains` | WIRED | KanbanFilterBar.vue:65, services/kanban.js:8, views.py:107-109 |
| `module.js` | `pages/pipe/[pipeId].vue` | `extendPages` with name `pipe-board`, path `/pipe/:pipeId` | WIRED | module.js lines 18-31 |
| `applicationTypes.js` | `pipe-board` route | `$router.push({ name: 'pipe-board', params: { pipeId: application.id } })` | WIRED | applicationTypes.js:44-46 |
| `RuleFillModal.vue` | `store/kanban.js` | `this.$store.commit('pipe/kanban/MOVE_CARD_BETWEEN_PHASES', ...)` after submit | WIRED | RuleFillModal.vue:183-188 |

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|-------------|---------------|-------------|--------|----------|
| VIEW-01 | 07-01, 07-02, 07-04 | Dedicated Kanban board view showing cards grouped by phases as columns | SATISFIED | Backend endpoint returns phases with cards; frontend renders PhaseColumn per phase at `/pipe/:pipeId` route; route registered in module.js |
| VIEW-02 | 07-02, 07-03, 07-04 | Drag-and-drop card movement between phases (enforces phase rules) | SATISFIED | DOM clone drag engine, stopDrag action awaits API (URL now correct with /pipe/pipe/cards/), ERROR_PHASE_RULE_VIOLATION triggers RuleFillModal |
| VIEW-03 | 07-02, 07-03 | SLA visual indicators on kanban cards (color-coded status) | SATISFIED | SLABadge.vue with green/yellow/red 8px dots; column headers show late/expired summary counts |
| VIEW-04 | 07-03, 07-04 | Card preview on hover/click within kanban view | SATISFIED | tippy.js 500ms hover → CardPreviewPopover; click → CardDetailPanel; popover visibility fixed via global CSS override |
| VIEW-05 | 07-01, 07-02, 07-04 | Kanban view supports filtering and sorting cards | SATISFIED | KanbanFilterBar debounces and dispatches applyFilters; backend handles filter__field_*, order_by, and search params |

All 5 requirements satisfied. No orphaned requirements — REQUIREMENTS.md maps VIEW-01 through VIEW-05 to Phase 7, all claimed by plans 07-01 through 07-04.

### Anti-Patterns Found

| File | Pattern | Severity | Assessment |
|------|---------|----------|------------|
| `PipeCardItem.vue:74,78` | `return null` | Info | Legitimate guard: returns null when card has no assignee |
| `CardPreviewPopover.vue:67,87,90` | `return null` / `return []` | Info | Legitimate guards: no card data, no assignee |
| `CardDetailPanel.vue:159,165` | `return []` / `return null` | Info | Legitimate guards: no card data, no current phase |
| `RuleFillModal.vue:126` | `return null` | Info | Legitimate guard: card not found in any stack |
| `PipeKanbanBoard.vue:288,300` | `return null` | Info | Legitimate guards: elementFromPoint returned null, no phase found |

No blocker anti-patterns. All `return null` / `return []` occurrences are guard clauses for missing data, not stub implementations. No TODO/FIXME/placeholder comments in kanban-specific code.

### Human Verification Required

Six items need human testing in a live browser:

#### 1. Drag-Drop Card Movement

**Test:** Open the kanban board, drag a card from one column to another.
**Expected:** DOM clone follows cursor during drag; source column dims; valid targets show green glow border; card moves to new column after API round-trip.
**Why human:** DOM event sequence (mousedown/mousemove/mouseup) and elementFromPoint target detection require a real browser.

#### 2. Hover Popover (CardPreviewPopover)

**Test:** Hover over a card for 500ms without dragging.
**Expected:** A popover appears on the right side with card title, up to 5 field values, assignee initials, SLA badge, and comment count. Content must be visible (not zero-size).
**Why human:** tippy.js requires a live DOM; the global CSS display:block override and the 500ms delay are runtime behaviors. The scoped/global CSS interaction can only be confirmed visually.

#### 3. Card Detail Panel Slide-In

**Test:** Click a card without dragging.
**Expected:** A panel slides in from the right (width 420px) with full card detail, phase badge, inline-editable fields, and unified activity timeline. Board remains visible behind the panel.
**Why human:** CSS transform animation (`transition: transform 0.3s ease`) and panel positioning require visual inspection.

#### 4. Inline Field Editing

**Test:** Open the detail panel, click a field value, change it, press Enter or click away.
**Expected:** Field saves via PATCH to `/pipe/pipe/cards/{id}/`; card in the corresponding board column also reflects the change.
**Why human:** Optimistic local update plus Vuex `UPDATE_CARD` sync requires confirming API round-trip and board reactivity at runtime.

#### 5. Search Filter

**Test:** Type a word in the filter search input.
**Expected:** After 300ms debounce, board re-fetches; columns update to show only cards whose title contains the search term.
**Why human:** The `search` key flows as a URLSearchParams entry — visual confirmation of filtered results requires a live board with test data.

#### 6. Real-Time Board Updates

**Test:** Open the board in two browser windows. Create or move a card in window A.
**Expected:** Window B's board columns update automatically without a page refresh.
**Why human:** WebSocket event flow requires two simultaneous sessions.

### Gaps Summary

No gaps. All must-haves across all four plan waves are verified at all three levels (exists, substantive, wired).

The phase includes four executed plans:
- **07-01**: Backend API, serializers, migrations, tests — all verified
- **07-02**: Frontend board, store, realtime, drag engine, SLA badges, filter bar — all verified
- **07-03**: Card preview popover, detail panel, timeline, rule-fill modal — all verified
- **07-04**: UAT bug fixes (URL prefix, popover CSS, search backend param) — all three fixes confirmed in codebase

The previous VERIFICATION.md (pre-07-04) claimed 15/15. This re-verification extends the scope to all 21 must-haves across all plans (adding plan 04's must-haves) and re-confirms the 07-04 fixes are present. No regressions found.

The phase goal is fully achieved: users can see all phases as columns with cards, drag cards between phases with rule enforcement, preview and inspect cards via popover and detail panel, filter the board by title and sort, and see real-time updates via WebSocket.

---

_Verified: 2026-02-26T22:15:00Z_
_Verifier: Claude (gsd-verifier)_
_Re-verification: Yes — incorporates all four plan waves including 07-04 UAT fixes_
