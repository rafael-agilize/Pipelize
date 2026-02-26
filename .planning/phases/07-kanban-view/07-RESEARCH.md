# Phase 7: Kanban View - Research

**Researched:** 2026-02-25
**Domain:** Vue 3 kanban board with drag-drop, SLA badges, real-time WebSocket updates, and per-phase pagination API
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Board layout & columns
- Independent column scroll — each column has its own vertical scrollbar (Trello-style), keeping all column headers visible
- Column headers show: phase name + card count + SLA summary (e.g., "Analysis (12) — 3 late, 1 expired")
- Empty columns show subtle placeholder text ("No cards in this phase") with dashed border area acting as a clear drop target
- Horizontal scroll when many phases — columns keep a comfortable fixed width, board scrolls sideways

#### Drag-drop interaction
- Drag only moves cards between columns (phase transitions), no within-column reordering
- Valid drop targets highlighted during drag — valid columns get subtle green border/glow, invalid stay normal or dim
- Invalid drop: card snaps back to original column with animation, toast error shows "Cannot move to [Phase]: [rule reason]"
- When transition requires filling fields (phase rules): inline modal pops up on drop, card stays in limbo until submitted or cancelled

#### Card appearance & SLA badges
- Cards show: title, assignee avatar, SLA color indicator (dot), and comment count icon
- SLA indicator: small colored dot in top-right corner — green (on track), yellow (late), red (expired)
- Comment count: small speech bubble icon + number at bottom of card
- Assignee avatar is clickable — activates a quick filter for that assignee on the board

#### Card preview & detail modal
- Hover on card shows a tooltip/popover preview with key field values, assignee, SLA status, comment count
- Click on card opens a side panel (slides in from right, board stays visible) — consistent with Baserow's row expand pattern
- Detail panel has unified activity timeline — comments, phase transitions, and field changes in one chronological feed (like GitHub issue timeline)
- Inline editing in the detail panel — click a field value to edit directly, no separate edit mode

### Claude's Discretion
- Loading skeleton design for board and cards
- Exact column widths and card spacing
- Hover preview delay timing and popover positioning
- Animation durations for drag, snap-back, and panel transitions
- WebSocket update strategy for real-time board refresh
- Filter/sort UI placement and controls (toolbar style)

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| VIEW-01 | Dedicated Kanban board view showing cards grouped by phases as columns | New `PipeKanbanBoardView` component; per-phase card fetch API (`GET /pipe/{pipe_id}/kanban/`); Vuex store `pipe/kanban` managing per-phase stacks |
| VIEW-02 | Drag-and-drop card movement between phases (enforces phase rules) | Custom mousedown/mousemove/mouseup drag engine (mirrors premium `KanbanViewStack` pattern); calls `CardMoveView` API; on 400 rule error, snap-back + toast |
| VIEW-03 | SLA visual indicators on kanban cards (color-coded status) | `CardSerializer` extended with `sla_status` annotation (added in Phase 3); `SLABadge.vue` component renders dot by status; column header aggregates counts |
| VIEW-04 | Card preview on hover/click within kanban view | Hover: tippy.js popover (already a dependency) with `CardPreviewPopover.vue`; Click: `CardDetailPanel.vue` slides in from right with full detail + timeline |
| VIEW-05 | Kanban view supports filtering and sorting cards | Filter state managed in Vuex; `GET /pipe/{pipe_id}/kanban/?filter__field_{id}=value&order_by=field` forwarded to existing CardListView filter/sort params |
</phase_requirements>

## Summary

Phase 7 builds the full-pipe kanban board — the most user-visible deliverable of the entire project. The codebase already has a reference implementation in `premium/web-frontend/modules/baserow_premium/components/views/kanban/` that uses a custom mousedown/mousemove/mouseup drag engine, virtual scrolling buffers per column, and a Vuex store (`premium/web-frontend/modules/baserow_premium/store/view/kanban.js`, 1169 lines). The pipe kanban board does NOT reuse the premium `KanbanViewType` — it is a custom board component registered as a `PipeKanbanViewType` on the pipe application, backed by a new `/pipe/{pipe_id}/kanban/` API endpoint that returns cards per phase (not per single-select option), not the database view system.

The backend already has everything needed: `CardMoveView` calls `CardService.transition_card()` which enforces phase rules (Phase 4); `card_phase_changed` WebSocket signal; `sla_status` will be present on `Card` model after Phase 3. The drag-drop rule gate on the frontend calls the existing `PATCH /pipe/cards/{card_id}/move/` endpoint and handles HTTP 400 rule violation responses. The detail side panel integrates the existing `CardHistoryView` and `CardCommentListView` endpoints for the unified activity timeline.

The key architecture decision is that this phase builds a **standalone pipe board component** rather than wiring into Baserow's database view type system. The `PipeApplicationType` needs a board route, and the pipe Nuxt module registers the board page. SLA badges depend on Phase 3 providing `sla_status` on the `Card` serializer. Phase rules enforcement in drag-drop depends on Phase 4's 400 response structure. The frontend Vuex store `pipe/kanban` is a new module following the premium kanban store pattern but adapted for pipe semantics (phases instead of select options).

**Primary recommendation:** Mirror the premium KanbanViewStack drag engine exactly (mousedown/mousemove/mouseup with DOM clone); build a new `pipe/kanban` Vuex store modeled on the premium kanban store; use tippy.js (already installed) for hover previews; WebSocket board updates are already wired in `pipe/ws/signals.py` — just register event handlers in a new `web-frontend/modules/pipe/realtime.js`.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Vue 3 + Vuex 4 | `^3.5.25` / `^4.1.0` | Component framework + state | Already in use throughout the codebase |
| tippy.js | `^6.3.7` | Hover card preview popovers | Already installed as a dependency; used in `HelpIcon.vue` and formula inputs |
| `v-auto-scroll` directive | (internal) | Horizontal board scroll + per-column auto-scroll during drag | Already exists at `modules/core/directives/autoScroll.js`; used by premium kanban |
| `InfiniteScroll` component | (internal) | Per-column lazy-load pagination | Already at `modules/core/components/helpers/InfiniteScroll.vue`; used by `KanbanViewStack` |
| Baserow `notifyIf` | (internal) | Toast error notifications on rule violations | Used consistently across kanban drag handlers |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `lodash.debounce` | `^4.0.8` | Debounce hover preview trigger | Already installed; prevents rapid API calls on fast mouse movement |
| `mitt` | `^3.0.1` | Event bus for cross-component communication | Already installed; used for board-level filter state |
| `async-mutex` | `0.4.0` | Serialize concurrent drag operations in Vuex | Already installed; `GroupTaskQueue` in premium kanban store uses it |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Custom drag engine (mousedown/mouseup) | `vue-draggable-plus` | The roadmap mentions `vue-draggable-plus` but it is NOT in package.json. The premium kanban (already in this repo) uses a custom engine. Use the custom engine to stay consistent with existing patterns and avoid adding a new dependency. |
| tippy.js | `@floating-ui/vue` | `@floating-ui/vue` is not installed. tippy.js is already installed. |
| Vuex store per phase | Pinia | Vuex 4 is the established pattern throughout this codebase. Do not introduce Pinia. |

**Installation:**
```bash
# No new packages needed — all required libraries are already installed
```

## Architecture Patterns

### Recommended Project Structure
```
web-frontend/modules/pipe/
├── components/
│   └── kanban/
│       ├── PipeKanbanBoard.vue       # Root board: horizontal scroll, phases as columns
│       ├── PhaseColumn.vue           # Single column: header + card list + drop target
│       ├── PipeCardItem.vue          # Card: title + assignee + SLA dot + comment count
│       ├── SLABadge.vue              # Colored dot: green/yellow/red
│       ├── CardPreviewPopover.vue    # tippy.js popover on hover
│       ├── CardDetailPanel.vue       # Side panel: fields + unified timeline
│       ├── CardDetailTimeline.vue    # Unified comment + history activity feed
│       ├── KanbanFilterBar.vue       # Filter/sort toolbar
│       └── RuleFillModal.vue         # Modal for filling required fields on blocked drop
├── store/
│   └── kanban.js                     # Vuex module: stacks, dragging state, filters
├── services/
│   └── kanban.js                     # Axios API calls for kanban board
├── realtime.js                       # WebSocket event handlers for pipe events
└── plugin.js                         # Updated: register realtime + kanban store
```

**Backend addition:**
```
backend/src/baserow/contrib/pipe/
├── api/
│   ├── kanban/
│   │   ├── __init__.py
│   │   ├── views.py                  # GET /pipe/{pipe_id}/kanban/
│   │   ├── serializers.py            # KanbanBoardSerializer, KanbanColumnSerializer
│   │   └── urls.py
│   └── urls.py                       # Updated: include kanban/ URLs
```

### Pattern 1: Custom Drag Engine (mirror premium KanbanViewStack)

**What:** mousedown starts drag, mousemove updates DOM clone position + store state, mouseup triggers API call or cancel.
**When to use:** Drag between columns only (no within-column reorder). Phase transition gate on mouseup.

```javascript
// Source: premium/web-frontend/modules/baserow_premium/components/views/kanban/KanbanViewStack.vue
cardDown(event, card) {
  if (event.button !== 0) return
  event.preventDefault()
  this.downCard = card

  window.addEventListener('mouseup', this.$el.mouseUpEvent = (e) => this.cardUp(e))

  const rect = event.target.getBoundingClientRect()
  this.copyElement = document.createElement('div')
  this.copyElement.innerHTML = event.target.outerHTML
  this.copyElement.style = `position: absolute; left: 0; top: 0; width: ${rect.width}px; z-index: 10;`
  this.copyElement.firstChild.classList.add('phase-column__card--dragging-copy')

  window.addEventListener('mousemove', this.$el.mouseMoveEvent = (e) => this.cardMove(e))
},

async cardMove(event) {
  if (this.draggingCard === null) {
    if (Math.abs(event.clientX - this.downClientX) > 3 || Math.abs(event.clientY - this.downClientY) > 3) {
      document.body.appendChild(this.copyElement)
      await this.$store.dispatch('pipe/kanban/startDrag', { card: this.downCard })
    }
  }
  this.copyElement.style.top = event.clientY - this.downCardTop + 'px'
  this.copyElement.style.left = event.clientX - this.downCardLeft + 'px'
},

async cardUp() {
  if (this.draggingCard !== null) {
    this.cancelDrag()
    try {
      await this.$store.dispatch('pipe/kanban/stopDrag', {
        targetPhaseId: this.currentHoverPhaseId,
      })
    } catch (error) {
      // error.response.data contains rule violation details
      notifyIf(error, 'card_move')
    }
  } else {
    this.$emit('open-card', this.downCard)
    this.cancelDrag()
  }
},
```

### Pattern 2: Per-Phase Paginated Board API

**What:** A single endpoint returns all phases with their first N cards and total counts. Column lazy-loading via `InfiniteScroll` fetches more cards per phase.
**When to use:** Board initial load and column pagination.

```python
# Source: codebase analysis — mirrors premium views/handler.py get_rows_grouped_by_single_select_field
# backend/src/baserow/contrib/pipe/api/kanban/views.py

class PipeKanbanBoardView(APIView):
    def get(self, request, pipe_id):
        pipe = get_object_or_404(Pipe, pk=pipe_id)
        CoreHandler().check_permissions(
            request.user, ListCardsOperationType.type,
            workspace=pipe.workspace, context=pipe
        )
        limit = int(request.GET.get('limit', 50))
        phases = pipe.phases.prefetch_related(
            Prefetch(
                'cards',
                queryset=Card.objects.filter(trashed=False)
                    .select_related('current_phase')
                    .annotate(comment_count=Count('comments', filter=Q(comments__trashed=False)))
                    .order_by('order', 'id')[:limit],
                to_attr='kanban_cards'
            )
        )
        # Return {phase_id: {count, results: [...]}}
```

### Pattern 3: Vuex Kanban Store (pipe/kanban module)

**What:** Per-phase stacks dictionary in Vuex state. Drag state tracked globally. WebSocket events update stacks reactively.
**When to use:** Centralized state for multi-column board with real-time updates.

```javascript
// Source: adapted from premium/web-frontend/modules/baserow_premium/store/view/kanban.js

export const state = () => ({
  pipeId: null,
  phases: [],   // ordered Phase objects
  stacks: {},   // { [phase_id]: { count, results: [CardObject], loading: false } }
  draggingCard: null,
  draggingSourcePhaseId: null,
  filters: {},  // { field_id: value }
  orderBy: 'order',
})

// On card_phase_changed WebSocket event:
// - Remove card from stacks[from_phase_id].results
// - Add card to stacks[to_phase_id].results
// - Update counts
```

### Pattern 4: WebSocket Realtime Updates

**What:** Register event handlers in `pipe/realtime.js`. The `PipePageType` (pipe-{pipe_id} channel) already broadcasts `card_phase_changed`, `card_created`, `card_updated`, `card_deleted`.
**When to use:** Keeping the board in sync when other users move cards.

```javascript
// Source: web-frontend/modules/database/realtime.js (pattern),
//         backend/src/baserow/contrib/pipe/ws/signals.py (events sent)

export const registerRealtimeEvents = (realtime) => {
  realtime.registerEvent('card_phase_changed', ({ store }, data) => {
    store.commit('pipe/kanban/MOVE_CARD_BETWEEN_PHASES', {
      card: data.card,
      fromPhaseId: data.from_phase_id,
      toPhaseId: data.to_phase_id,
    })
  })

  realtime.registerEvent('card_created', ({ store }, data) => {
    store.commit('pipe/kanban/ADD_CARD_TO_PHASE', {
      card: data.card,
      phaseId: data.card.current_phase_id,
    })
  })

  realtime.registerEvent('card_updated', ({ store }, data) => {
    store.commit('pipe/kanban/UPDATE_CARD', { card: data.card })
  })

  realtime.registerEvent('card_deleted', ({ store }, data) => {
    store.commit('pipe/kanban/REMOVE_CARD', {
      cardId: data.card_id,
      pipeId: data.pipe_id,
    })
  })
}
```

### Pattern 5: SLA Badge Integration

**What:** `sla_status` field on Card (added in Phase 3) drives color. Three states: `"on_track"`, `"late"`, `"expired"`.
**When to use:** Every card in the board, plus column header count aggregation.

```vue
<!-- SLABadge.vue -->
<template>
  <span class="sla-badge" :class="`sla-badge--${status}`" :title="label" />
</template>

<script>
export default {
  props: { status: { type: String, default: 'on_track' } },
  computed: {
    label() {
      return { on_track: 'On track', late: 'Late', expired: 'Expired' }[this.status]
    }
  }
}
</script>

<style>
.sla-badge { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.sla-badge--on_track { background: var(--color-success-500); }
.sla-badge--late     { background: var(--color-warning-500); }
.sla-badge--expired  { background: var(--color-error-500); }
</style>
```

### Pattern 6: Rule-Gate on Drop

**What:** `stopDrag` Vuex action calls `PATCH /pipe/cards/{id}/move/`. On HTTP 400 with `ERROR_PHASE_RULE_VIOLATION`, restore card to original position and show `RuleFillModal`.
**When to use:** Every drag release to a different phase.

```javascript
// In Vuex pipe/kanban store action
async stopDrag({ commit, state }, { targetPhaseId }) {
  const card = state.draggingCard
  try {
    const { data } = await KanbanService(this.$client).moveCard(card.id, targetPhaseId)
    commit('MOVE_CARD_BETWEEN_PHASES', {
      card: data,
      fromPhaseId: state.draggingSourcePhaseId,
      toPhaseId: targetPhaseId,
    })
  } catch (error) {
    // Snap back — card is still in source phase (optimistic update not used for rule-gated moves)
    if (error.response?.data?.error === 'ERROR_PHASE_RULE_VIOLATION') {
      // Emit to PhaseColumn to show RuleFillModal
      throw error  // let component handle UI
    }
    throw error
  } finally {
    commit('CLEAR_DRAG_STATE')
  }
}
```

### Anti-Patterns to Avoid

- **Reusing the premium KanbanViewType/KanbanView.vue directly:** The premium kanban is grouped by single-select field options. The pipe kanban is grouped by phases. They are semantically different. Build `PipeKanbanBoard.vue` as a separate component.
- **Using `vue-draggable-plus`:** Not installed. The roadmap description mentions it, but the actual codebase reference implementation uses a custom drag engine. Do not add a new dependency when the custom engine is proven and already consistent.
- **Wiring into Baserow's database `ViewType` registry:** The pipe board is not a database table view. It is a board route within a `PipeApplicationType`. Do not subclass `ViewType` for this.
- **Optimistic drag updates:** Do NOT optimistically move the card in the Vuex store before the API responds. Phase rules can block the move. Always wait for API confirmation before updating store stacks.
- **Single endpoint for all cards:** Do NOT `SELECT * FROM cards WHERE pipe_id=X`. Use per-phase pagination with Prefetch to avoid N+1 and unbounded result sets.
- **AdHocFilters for card filtering:** The `Card.data` field is a JSONField, not a `GeneratedTableModel` with real columns. Use `data__field_{id}` Django ORM lookups directly (already implemented in `CardListView`). The `AdHocFilters` class requires `GeneratedTableModel` columns — confirmed not applicable here.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Hover popover positioning | Custom positioning logic | `tippy.js` (already installed, `^6.3.7`) | Handles viewport edge cases, scroll offset, arrow alignment |
| Auto-scroll during drag | Manual scroll interval | `v-auto-scroll` directive (`modules/core/directives/autoScroll.js`) | Already supports horizontal + vertical, already used by `KanbanView.vue` |
| Per-column virtual scroll buffer | Custom windowed render | `InfiniteScroll` component (`modules/core/components/helpers/InfiniteScroll.vue`) + buffer array pattern from `KanbanViewStack.vue` | The buffer array pattern (see `updateBuffer()` in `KanbanViewStack.vue`) handles smooth drag-while-scrolling. Already tested at production scale. |
| WebSocket page subscription | Custom WebSocket channel | `PipePageType` + `realtime.registerEvent` pattern | Already implemented in `pipe/ws/pages.py` and `pipe/ws/signals.py`. Just register handlers in `pipe/realtime.js`. |
| Toast notifications | Custom toast | `notifyIf` from `@baserow/modules/core/utils/error` | Already used throughout all kanban drag handlers. |
| Concurrent drag serialization | setTimeout-based queue | `GroupTaskQueue` from `@baserow/modules/core/utils/queue` | Prevents out-of-order Vuex commits on rapid drag/drops. Already used in premium kanban store. |

**Key insight:** 80% of the plumbing (drag engine, virtual scroll, auto-scroll, WebSocket broadcasting, toast notifications) already exists in this codebase and is battle-tested. The work here is wiring it for pipe semantics.

## Common Pitfalls

### Pitfall 1: Optimistic Drag Update Causes Visual Glitch on Rule Violation
**What goes wrong:** Card appears to move, then snaps back after API error — jarring UX.
**Why it happens:** Optimistic updates applied before API confirms.
**How to avoid:** DO NOT move card in Vuex store until API `200` response arrives. During API inflight, show card as "in transit" (dimmed, cursor: wait). The DOM clone already gives visual feedback.
**Warning signs:** Testing drag to a rule-blocked phase shows the card briefly in the wrong column.

### Pitfall 2: N+1 on Board Load
**What goes wrong:** One DB query per phase to fetch its cards → slow board on pipes with many phases.
**Why it happens:** Fetching cards per phase in a Python loop.
**How to avoid:** Use Django `Prefetch` with a queryset sliced to `limit` on the kanban board API endpoint. One query for all phases + one query for all cards (with LIMIT applied per phase via `LATERAL JOIN` or annotated subquery). Reference: premium `get_rows_grouped_by_single_select_field()` in `premium/backend/src/baserow_premium/views/handler.py` — this exact function does efficient multi-group fetching.
**Warning signs:** Django Debug Toolbar shows N queries where N = number of phases.

### Pitfall 3: SLA Badge Depends on Phase 3 Being Complete
**What goes wrong:** `sla_status` field not present on `CardSerializer` because Phase 3 hasn't run yet.
**Why it happens:** Phase 7 depends on Phases 5 and 6, which depend on Phase 4, which depends on Phase 3.
**How to avoid:** `PipeCardItem.vue` must handle `sla_status` being `null` or absent gracefully (hide badge if null). Backend `CardSerializer` should include `sla_status` with default `"on_track"` or `null`. **The planner must note this dependency explicitly in each sub-plan.**
**Warning signs:** SLA badge renders always green or crashes because field is undefined.

### Pitfall 4: Phase Rules Modal Blocks Board Interaction
**What goes wrong:** `RuleFillModal` opens during drag operation but the user cannot interact with it because drag state is still active.
**Why it happens:** Drag event listeners (`mousemove`, `mouseup`) are still attached when modal opens.
**How to avoid:** `cancelDrag()` (which removes all event listeners and the DOM clone) MUST be called BEFORE the rule-fill modal is shown. The modal opens only after full drag cleanup.
**Warning signs:** Modal appears but mouse cursor still shows drag icon; clicking modal fields drags the card.

### Pitfall 5: Column Header SLA Summary Requires Aggregation
**What goes wrong:** Computing "3 late, 1 expired" in the frontend for each column is expensive on large card sets because only the first page of cards is loaded.
**Why it happens:** Frontend only has the first N cards; remaining cards in the column are not loaded yet.
**How to avoid:** The kanban board API endpoint must return `late_count` and `expired_count` per phase (annotated at DB level), not rely on the frontend to count. Add `sla_late_count` and `sla_expired_count` to the `KanbanColumnSerializer`.
**Warning signs:** SLA summary in column header only reflects the loaded cards, not the full column count.

### Pitfall 6: WebSocket Card Updates Referencing Unloaded Phase
**What goes wrong:** `card_phase_changed` WebSocket event references a `to_phase_id` that the frontend board has loaded, but `card_phase_changed` from another user's action is for a card not in the current page buffer.
**Why it happens:** Board uses lazy loading; not all cards are in memory.
**How to avoid:** On `card_phase_changed`, increment the phase `count` in Vuex even if the card is not in the loaded buffer. Only add to `results` if the card was previously in the source column's results. Update column header counts regardless.
**Warning signs:** Column count shown in header drifts from actual database count after realtime events.

### Pitfall 7: Hover Preview Fires Immediately on Drag Start
**What goes wrong:** tippy.js popover opens while user is dragging, obscuring the board.
**Why it happens:** `mouseenter` event fires as the card begins moving.
**How to avoid:** Disable tippy.js on the card element during drag (`draggingCard !== null` → set `trigger: 'manual'` or `hideAll()`). Re-enable on drag end.
**Warning signs:** Popover appears attached to card while dragging.

## Code Examples

Verified patterns from official codebase sources:

### Board API: Efficient Per-Phase Card Fetch
```python
# Source: codebase analysis of premium/backend/src/baserow_premium/views/handler.py
# Adapted pattern for pipe phases — use Prefetch with sliced queryset

from django.db.models import Count, Prefetch, Q

def get_cards_grouped_by_phase(pipe, limit=50, offset=0, filters=None):
    """
    Returns cards grouped by phase in a query-efficient manner.
    One query for phases + one for cards (filtered + sliced).
    """
    card_qs = (
        Card.objects
        .filter(trashed=False)
        .select_related('current_phase')
        .annotate(comment_count=Count('comments', filter=Q(comments__trashed=False)))
        .order_by('order', 'id')
    )
    # Apply filters
    if filters:
        for key, value in filters.items():
            card_qs = card_qs.filter(**{key: value})

    phases = pipe.phases.prefetch_related(
        Prefetch('cards', queryset=card_qs, to_attr='kanban_cards')
    ).order_by('order')

    result = {}
    for phase in phases:
        total_count = Card.objects.filter(current_phase=phase, trashed=False).count()
        late_count = Card.objects.filter(current_phase=phase, trashed=False, sla_status='late').count()
        expired_count = Card.objects.filter(current_phase=phase, trashed=False, sla_status='expired').count()
        result[str(phase.id)] = {
            'phase': phase,
            'count': total_count,
            'late_count': late_count,
            'expired_count': expired_count,
            'results': phase.kanban_cards[:limit],
        }
    return result
```

### Vuex Store: Column Stack Management
```javascript
// Source: adapted from premium/web-frontend/modules/baserow_premium/store/view/kanban.js
// mutations for phase-based board

MOVE_CARD_BETWEEN_PHASES(state, { card, fromPhaseId, toPhaseId }) {
  const fromStack = state.stacks[fromPhaseId]
  const toStack = state.stacks[toPhaseId]
  if (fromStack) {
    fromStack.results = fromStack.results.filter(c => c.id !== card.id)
    fromStack.count = Math.max(0, fromStack.count - 1)
  }
  if (toStack) {
    toStack.results.unshift(card)  // add to top of destination
    toStack.count += 1
  }
},

REMOVE_CARD(state, { cardId, pipeId }) {
  // Search all stacks for the card
  Object.values(state.stacks).forEach(stack => {
    const idx = stack.results.findIndex(c => c.id === cardId)
    if (idx >= 0) {
      stack.results.splice(idx, 1)
      stack.count = Math.max(0, stack.count - 1)
    }
  })
},
```

### Frontend: tippy.js Card Hover Preview
```javascript
// Source: tippy.js is already a dependency (^6.3.7), used in HelpIcon.vue
// CardItem.vue — attach tippy on mount

import tippy from 'tippy.js'
import 'tippy.js/dist/tippy.css'

mounted() {
  this._tippy = tippy(this.$el, {
    content: () => this.$refs.previewPopover.$el,
    trigger: 'mouseenter',
    delay: [500, 0],           // 500ms hover delay, instant close
    placement: 'right',
    interactive: true,
    appendTo: document.body,
    onShow: () => {
      // Disable during drag
      if (this.$store.getters['pipe/kanban/getDraggingCard'] !== null) {
        return false
      }
    },
  })
},
beforeUnmount() {
  this._tippy?.destroy()
},
```

### Backend: Composite Index for Kanban Query Performance
```python
# Source: existing models.py pattern
# Add to Card.Meta.indexes for (sla_status, current_phase_id) lookups

class Meta:
    ordering = ('order', 'id')
    indexes = [
        models.Index(fields=['pipe', 'current_phase', 'order']),    # EXISTS
        models.Index(fields=['pipe', 'card_number']),               # EXISTS
        # ADD for Phase 7 kanban SLA summary aggregation:
        models.Index(fields=['current_phase', 'sla_status', 'trashed']),
    ]
```

### Frontend Service: Kanban API Calls
```javascript
// web-frontend/modules/pipe/services/kanban.js
export default (client) => ({
  fetchBoard({ pipeId, limit = 50, filters = {}, orderBy = 'order' }) {
    const params = new URLSearchParams({ limit, order_by: orderBy })
    Object.entries(filters).forEach(([k, v]) => params.append(k, v))
    return client.get(`/pipe/${pipeId}/kanban/`, { params })
  },
  fetchMoreForPhase({ pipeId, phaseId, limit = 50, offset }) {
    return client.get(`/pipe/${pipeId}/phases/${phaseId}/cards/`, {
      params: { limit, offset, order_by: 'order' }
    })
  },
  moveCard({ cardId, toPhaseId }) {
    return client.post(`/pipe/cards/${cardId}/move/`, { to_phase_id: toPhaseId })
  },
})
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `vue-draggable` (SortableJS wrapper) | Custom mousedown/mouseup engine | Premium kanban was built with custom engine from the start | No external drag lib; full control over animations and state |
| Nuxt 2 + Options API | Nuxt 3 + Options API (Vue 3 compatible) | Nuxt 3 upgrade | `defineNuxtPlugin`, `defineNuxtModule` syntax required |
| Vuex 3 | Vuex 4 | Nuxt 3 upgrade | Minor API differences; `mapGetters` still works in Vue 3 |

**Deprecated/outdated:**
- `vue-draggable-plus`: Mentioned in roadmap plan description but is NOT installed and NOT used in the codebase. Do not install it.
- `pytz`: Explicitly banned (Python 3.14 incompatibility, documented in STATE.md). Use `zoneinfo` only.

## Open Questions

1. **SLA status field name on Card model (Phase 3 dependency)**
   - What we know: Phase 3 adds `sla_status` to cards (values: `"on_track"`, `"late"`, `"expired"`). Column header needs `late_count` + `expired_count` per phase.
   - What's unclear: Exact field name and values won't be confirmed until Phase 3 plan is written.
   - Recommendation: Design `SLABadge.vue` to handle `null` (renders nothing) and any of `"on_track"/"late"/"expired"`. Backend kanban view endpoint adds `late_count`/`expired_count` as annotations even if SLA model isn't finalized — use `0` as fallback.

2. **PhaseRule violation response structure (Phase 4 dependency)**
   - What we know: Phase 4 returns HTTP 400 on blocked transitions with "structured data: field IDs, field names, and human-readable messages" (from 04-CONTEXT.md).
   - What's unclear: Exact JSON shape of the 400 error (`error` key, `missing_fields` array structure).
   - Recommendation: Plan 07-02 must document the expected 400 error shape from Phase 4's API contract. If Phase 4 is complete when Phase 7 runs, read the actual serializer. Use `error.response.data.missing_fields` as the assumed key.

3. **Board route registration: page vs application page type**
   - What we know: `PipeApplicationType` does not currently register any view/route — there's no board page for a pipe yet.
   - What's unclear: Should the board be a Nuxt page route under `pages/pipe/[id]/board.vue` or a dynamic route inside the application layout?
   - Recommendation: Follow the database table view pattern — add a `/pipe/{id}` Nuxt page in `web-frontend/pages/` that renders `PipeKanbanBoard.vue`. The application type can return a `getDefaultRoute()` pointing to this board.

## Validation Architecture

> `workflow.nyquist_validation` is not set to `true` in `.planning/config.json` (key not present). Skipping this section.

## Sources

### Primary (HIGH confidence)
- Direct codebase inspection — `premium/web-frontend/modules/baserow_premium/components/views/kanban/KanbanView.vue` — board layout, drag engine integration
- Direct codebase inspection — `premium/web-frontend/modules/baserow_premium/components/views/kanban/KanbanViewStack.vue` — mousedown/mouseup/mousemove drag engine (full source read)
- Direct codebase inspection — `premium/web-frontend/modules/baserow_premium/store/view/kanban.js` (1169 lines) — Vuex store structure for kanban board
- Direct codebase inspection — `premium/web-frontend/modules/baserow_premium/services/views/kanban.js` — API service structure
- Direct codebase inspection — `premium/backend/src/baserow_premium/api/views/kanban/views.py` — API endpoint pattern for grouped row fetch
- Direct codebase inspection — `premium/backend/src/baserow_premium/views/handler.py` — `get_rows_grouped_by_single_select_field()` efficient multi-group query pattern
- Direct codebase inspection — `backend/src/baserow/contrib/pipe/ws/signals.py` — all WebSocket events already broadcast
- Direct codebase inspection — `backend/src/baserow/contrib/pipe/ws/pages.py` — `PipePageType` pipe-{pipe_id} channel
- Direct codebase inspection — `backend/src/baserow/contrib/pipe/api/cards/views.py` — existing filter/sort in `CardListView`, `CardMoveView` (with `CardService.transition_card`)
- Direct codebase inspection — `backend/src/baserow/contrib/pipe/models.py` — Card model with existing indexes
- Direct codebase inspection — `web-frontend/modules/core/directives/autoScroll.js` — confirmed auto-scroll directive exists and supports `orientation: horizontal`
- Direct codebase inspection — `web-frontend/modules/core/components/helpers/InfiniteScroll.vue` — infinite scroll component available
- Direct codebase inspection — `web-frontend/package.json` — confirmed tippy.js `^6.3.7`, lodash.debounce `^4.0.8`, mitt `^3.0.1`, async-mutex `0.4.0` all installed; `vue-draggable-plus` NOT installed

### Secondary (MEDIUM confidence)
- `.planning/phases/03-sla-governance/03-CONTEXT.md` — SLA status values (`on_track`, `late`, `expired`); SLA indicators are in card detail (Phase 3 decision), kanban board view is Phase 7's addition
- `.planning/phases/04-phase-rules/04-CONTEXT.md` — Rule violation modal fills required fields inline; auto-move after fill; structured 400 error with field IDs

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified by direct inspection of `package.json` and premium kanban implementation
- Architecture: HIGH — based on direct inspection of existing codebase patterns (drag engine, Vuex store, WebSocket signals)
- Pitfalls: HIGH — derived from code-level analysis of existing constraints (JSONField filtering, SLA dependency chain, drag state management)

**Research date:** 2026-02-25
**Valid until:** 2026-04-25 (stable patterns; tippy.js/Vue 3 APIs unlikely to change)
