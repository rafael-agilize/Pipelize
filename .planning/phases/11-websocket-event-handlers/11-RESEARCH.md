# Phase 11: WebSocket Event Handlers - Research

**Researched:** 2026-02-27
**Domain:** Frontend WebSocket event handling (Vue 3 / Vuex / Nuxt 3), real-time kanban updates
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Phase column updates
- New columns slide in smoothly at the correct position (animated insert)
- Deleted columns fade out, cards relocate to a fallback phase (not lost visually)
- Reordered columns animate to new positions (smooth slide)
- Updated columns (renamed/settings) get a subtle highlight flash on the header, then return to normal

#### Card restore appearance
- Restored cards appear at the top of their original phase column
- If the original phase no longer exists, card falls back to the first phase
- Entry animation: slide-in only — no extra highlight effect
- No toast or notification to other users — card just appears in the column

#### Comment notifications
- Comment count badge on the kanban card updates in real-time when new comments arrive
- If card detail panel is open, new comments live-append at the bottom of the thread
- No typing indicators — comments appear fully formed when submitted
- No sound or browser notifications — visual updates only

#### Conflict edge cases
- Mid-drag on a deleted phase: cancel drag, card snaps back, brief message "Phase was removed"
- Card detail panel open when card is moved by someone else: phase indicator updates live, panel stays open
- User editing a field when card is updated via WS: don't interrupt — queue WS updates, apply when user saves/cancels
- Rapid successive events (e.g., bulk reorder): batch with ~200ms debounce, apply as one update

### Claude's Discretion
- Exact animation durations and easing functions
- Debounce window tuning (200ms suggested but adjustable)
- Fallback behavior for any edge cases not covered above
- CSS transition implementation details

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| VIEW-01 | Dedicated Kanban board view showing cards grouped by phases as columns | All 6 missing event handlers directly update the `pipe/kanban` Vuex store that VIEW-01 renders from |
| CARD-08 | User can add threaded comments on a card | `comment_created` handler updates the comment count badge on kanban cards and live-appends to the open CardDetailPanel |
</phase_requirements>

## Summary

Phase 11 is a pure frontend task: the backend already broadcasts all 10 WebSocket event types via `ws/signals.py`. The gap is in `web-frontend/modules/pipe/realtime.js`, which currently handles only 4 of the 10 events (`card_phase_changed`, `card_created`, `card_updated`, `card_deleted`). Six event types are unhandled: `phase_created`, `phase_updated`, `phase_deleted`, `phases_reordered`, `card_restored`, and `comment_created`.

The kanban Vuex store (`store/kanban.js`) already has all the mutations needed for phase lifecycle: `ADD_PHASE`, `REMOVE_PHASE`, `REORDER_PHASES`, `UPDATE_PHASE`, and `ADD_CARD_TO_PHASE` (for card_restored). The only new store mutation needed is incrementing `comment_count` on a specific card, which requires a new `INCREMENT_CARD_COMMENT_COUNT` mutation (or patching via `UPDATE_CARD`). For the open `CardDetailPanel`, the comment live-append requires either a Vuex-mediated approach or a Vue `$bus` event — the codebase does not use `$bus` in the pipe module at all; the correct pattern is to add a reactive piece of state to the store.

A critical discovered gap: the WS signals send cards using `CardSerializer` (from `api/cards/serializers.py`), which does NOT include `comment_count`. This field only exists on `KanbanCardSerializer` (from `api/kanban/serializers.py`). When `card_created`, `card_restored`, or `card_updated` WS events fire, the card object landing in the store will have `comment_count = undefined`. The `PipeCardItem.vue` renders `card.comment_count > 0` — so the badge simply won't show, but no error occurs. For `card_restored`, which adds a card to a phase column, the card will land with `comment_count = undefined`; this should default to 0 in the template guard. This is acceptable for now (a restored card has a known prior comment count that only matters when the panel is open).

**Primary recommendation:** Implement all 6 handlers in `realtime.js` using existing store mutations, add one new store mutation for comment count increments, and use a store-based flag (`pendingComments` array or `lastComment` object keyed by card ID) to push comments to the open CardDetailPanel.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `$realtime.registerEvent` | Baserow internal | Register named WS event handler | All pipe WS handlers already use this pattern in `realtime.js` |
| Vuex mutations | Vuex 4 (via Nuxt 3) | Update reactive kanban state | All existing 4 handlers commit directly to `pipe/kanban` store |
| `lodash/debounce` | Already in project | Batch rapid successive events | Used by `paginatedDropdown.js` mixin; verified in codebase |
| CSS transitions | Browser native | Animate column add/remove/reorder | Already in use in `.kanban-board__column-enter` and `PhaseColumn.vue` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `Vue.nextTick` | Vue 3 built-in | Wait for DOM update after store commit before triggering animation | After inserting new phase column into DOM |
| `store.dispatch('toast/error', ...)` | Baserow core | Show inline toast for conflict messages | "Phase was removed" during mid-drag conflict |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Vuex store for comment pass-through | `$bus` event emitter | `$bus` is not used anywhere in the pipe module; store approach is consistent |
| CSS class-based animation triggers | FLIP animations | CSS classes are sufficient given existing `columnSlideIn` keyframe already defined |
| Re-fetch board on phase events | Local store mutation | Re-fetch causes flicker and race conditions; mutations are instant |

**Installation:**
No new packages required. All tools already present in the project.

## Architecture Patterns

### Recommended Project Structure

The implementation touches exactly 3 files:

```
web-frontend/modules/pipe/
├── realtime.js           # Add 6 new registerEvent() calls
├── store/kanban.js       # Add INCREMENT_CARD_COMMENT_COUNT mutation + pendingComment state
└── components/kanban/
    ├── PipeKanbanBoard.vue   # Handle dragging-while-phase-deleted conflict
    └── CardDetailPanel.vue   # Watch store for incoming comments and append to thread
```

### Pattern 1: registerEvent handler structure
**What:** Each WS event handler receives `({ store, app }, data)` and synchronously commits to the store.
**When to use:** All 6 new handlers follow this exact pattern — see existing 4 handlers as the template.
**Example:**
```javascript
// Source: web-frontend/modules/pipe/realtime.js (existing pattern)
realtime.registerEvent('phase_created', ({ store }, data) => {
  store.commit('pipe/kanban/ADD_PHASE', data.phase)
})

realtime.registerEvent('phase_deleted', ({ store }, data) => {
  // Cancel drag if active on the deleted phase
  const dragging = store.getters['pipe/kanban/getDraggingCard']
  const draggingSourcePhaseId = store.state['pipe/kanban']?.draggingSourcePhaseId
  if (dragging && draggingSourcePhaseId === data.phase_id) {
    store.commit('pipe/kanban/CLEAR_DRAG_STATE')
    // Toast handled by PipeKanbanBoard watching store, not here
  }
  // Relocate orphaned cards to first available phase before removing
  store.commit('pipe/kanban/RELOCATE_CARDS_FROM_PHASE', {
    fromPhaseId: data.phase_id,
  })
  store.commit('pipe/kanban/REMOVE_PHASE', data.phase_id)
})
```

### Pattern 2: Debounce for bulk reorder events
**What:** `phases_reordered` may fire multiple times in rapid succession during bulk operations. The 200ms debounce collapses them.
**When to use:** Only for `phases_reordered` — other events are always individual.
**Example:**
```javascript
// Source: lodash/debounce pattern — lodash already in project
import debounce from 'lodash/debounce'

const debouncedReorder = debounce((store, order) => {
  store.commit('pipe/kanban/REORDER_PHASES', order)
}, 200)

realtime.registerEvent('phases_reordered', ({ store }, data) => {
  debouncedReorder(store, data.order)
})
```

### Pattern 3: Comment live-append via Vuex pending state
**What:** `CardDetailPanel` watches a Vuex getter for new incoming comments keyed by card ID. When `comment_created` fires and the panel is open for that card, the comment appends to the local `comments` array.
**When to use:** Required because `CardDetailPanel` is a component, not accessible from `realtime.js` directly.
**Example:**
```javascript
// In store/kanban.js — new state and mutation
state: {
  // ... existing state ...
  pendingComment: null, // { cardId, comment } — cleared after consumption
}

mutations: {
  SET_PENDING_COMMENT(state, { cardId, comment }) {
    state.pendingComment = { cardId, comment }
  },
  CLEAR_PENDING_COMMENT(state) {
    state.pendingComment = null
  },
  INCREMENT_CARD_COMMENT_COUNT(state, { cardId }) {
    for (const phaseId of Object.keys(state.stacks)) {
      const stack = state.stacks[phaseId]
      const card = stack.results.find((c) => c.id === cardId)
      if (card) {
        card.comment_count = (card.comment_count || 0) + 1
        return
      }
    }
  },
}

// In realtime.js
realtime.registerEvent('comment_created', ({ store }, data) => {
  store.commit('pipe/kanban/INCREMENT_CARD_COMMENT_COUNT', { cardId: data.card_id })
  store.commit('pipe/kanban/SET_PENDING_COMMENT', {
    cardId: data.card_id,
    comment: data.comment,
  })
})

// In CardDetailPanel.vue — watch for pending comment
computed: {
  pendingComment() {
    return this.$store.state['pipe/kanban'].pendingComment
  }
},
watch: {
  pendingComment(val) {
    if (val && val.cardId === this.cardId) {
      // Only append if it's not already in the list (avoid duplicates from own submissions)
      const exists = this.comments.some((c) => c.id === val.comment.id)
      if (!exists) {
        this.comments.push(val.comment)
      }
      this.$store.commit('pipe/kanban/CLEAR_PENDING_COMMENT')
    }
  }
}
```

### Pattern 4: Phase column animation via CSS class toggle
**What:** New phase columns get a CSS animation class applied on entry. The existing `kanban-board__column-enter` keyframe in `PipeKanbanBoard.vue` already handles new column slide-in. Phase deletion fade-out requires adding a CSS exit animation triggered by a `v-if` false transition.
**When to use:** `phase_created` (slide-in) and `phase_deleted` (fade-out + relocate cards).

The existing approach in `PipeKanbanBoard.vue` renders `PhaseColumn` with:
```html
<PhaseColumn
  v-for="(phase, idx) in phases"
  :key="phase.id"
  class="kanban-board__column-enter"
  ...
/>
```
When `ADD_PHASE` commits, Vue re-renders and the new column gets the `kanban-board__column-enter` class with its animation. This already works for `phase_created` — no additional logic needed.

For deletion fade-out, Vue's `<TransitionGroup>` is the idiomatic approach. However, the existing board does not use TransitionGroup. The simplest approach that fits the existing code style: add a CSS `leave-active` animation by wrapping the `v-for` in a `<TransitionGroup name="phase-col">` and defining `phase-col-leave-active` / `phase-col-leave-to` CSS rules.

### Pattern 5: Header flash animation for phase_updated
**What:** When a phase is renamed or updated, the column header briefly flashes (a highlight that appears then fades).
**When to use:** `phase_updated` event — highlight the specific column.
**Example:**
```javascript
// In realtime.js
realtime.registerEvent('phase_updated', ({ store }, data) => {
  store.commit('pipe/kanban/UPDATE_PHASE', data.phase)
  store.commit('pipe/kanban/SET_PHASE_HIGHLIGHT', { phaseId: data.phase.id })
  // Auto-clear after animation duration
  setTimeout(() => {
    store.commit('pipe/kanban/CLEAR_PHASE_HIGHLIGHT', { phaseId: data.phase.id })
  }, 1200)
})
```
```javascript
// In store/kanban.js — add highlightedPhaseIds set
state: {
  highlightedPhaseIds: new Set(),
}
mutations: {
  SET_PHASE_HIGHLIGHT(state, { phaseId }) {
    state.highlightedPhaseIds = new Set([...state.highlightedPhaseIds, phaseId])
  },
  CLEAR_PHASE_HIGHLIGHT(state, { phaseId }) {
    const next = new Set(state.highlightedPhaseIds)
    next.delete(phaseId)
    state.highlightedPhaseIds = next
  }
}
```

**WARNING:** Vuex state with `Set` objects is not reactive in Vue 2 style, but this project uses Vue 3 / Vuex 4, where Sets are reactive via Proxy. Alternatively, use a plain object `{ [phaseId]: true }` to avoid any reactivity edge cases.

### Pattern 6: card_restored fallback phase logic
**What:** The WS payload includes `card.current_phase_id`. If that phase is no longer in `state.phases`, use the first phase.
```javascript
realtime.registerEvent('card_restored', ({ store }, data) => {
  const phases = store.getters['pipe/kanban/getPhases']
  const phaseExists = phases.some((p) => p.id === data.card.current_phase_id)
  const targetPhaseId = phaseExists
    ? data.card.current_phase_id
    : (phases[0]?.id ?? null)
  if (targetPhaseId !== null) {
    store.commit('pipe/kanban/ADD_CARD_TO_PHASE', {
      card: { ...data.card, comment_count: data.card.comment_count ?? 0 },
      phaseId: targetPhaseId,
    })
  }
})
```

### Anti-Patterns to Avoid
- **Re-fetching the board on every WS event:** Causes full re-render flicker, race conditions with in-flight API calls, and breaks the user's scroll position.
- **Using `$bus` for comment pass-through:** Not used in the pipe module. Vuex state is the established pattern for cross-component communication here.
- **Mutating `highlightedPhaseIds` Set directly:** Vue 3 reactivity tracks Set mutations, but replacing the reference is safer and more explicit.
- **Forgetting RELOCATE_CARDS_FROM_PHASE before REMOVE_PHASE:** If a phase is deleted while it holds cards in the store, REMOVE_PHASE also deletes the stack — those cards are lost from the UI. Must relocate before removing.
- **Applying debounce to all phase events:** Only `phases_reordered` warrants debouncing. Individual CRUD events must be applied immediately.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Debounce | Custom timer accumulator | `lodash/debounce` | Edge cases around leading/trailing calls, already in the project |
| Column enter animation | JavaScript animation library | CSS keyframe already defined (`columnSlideIn`) | Less code, GPU-accelerated, no extra dep |
| Comment deduplication | Custom ID set | `Array.find` check before push | Simple, synchronous, no infrastructure needed |
| Vuex reactivity for Set | Custom reactive wrapper | Use plain object `{ [phaseId]: true }` | Zero risk of reactivity pitfalls |

**Key insight:** The store mutations `ADD_PHASE`, `REMOVE_PHASE`, `REORDER_PHASES`, `UPDATE_PHASE`, and `ADD_CARD_TO_PHASE` are all already written and tested in production by the local user actions. The WS handlers are wiring the same mutations to network events — minimal new code.

## Common Pitfalls

### Pitfall 1: RELOCATE before REMOVE for phase_deleted
**What goes wrong:** `REMOVE_PHASE` deletes `state.stacks[phaseId]`, which contains the cards. If cards are not relocated first, they vanish from the board with no animation.
**Why it happens:** The backend broadcasts `phase_deleted` after all cards have been reassigned server-side (or the phase was empty). But the frontend store may still hold cards in that phase's stack if the user hasn't refreshed.
**How to avoid:** Add a `RELOCATE_CARDS_FROM_PHASE` mutation that moves all cards from the deleted phase's stack into the first remaining phase's stack before calling `REMOVE_PHASE`.
**Warning signs:** Cards disappear from kanban when a phase is deleted remotely.

### Pitfall 2: comment_count missing on WS card payloads
**What goes wrong:** `card_created`, `card_restored`, `card_updated`, and `card_phase_changed` WS events use `CardSerializer`, not `KanbanCardSerializer`. The `comment_count` field is only in `KanbanCardSerializer`. Cards arriving via WS will have `comment_count = undefined`.
**Why it happens:** WS signals were written to reuse the existing card detail serializer, not the kanban-specific one. This is a backend design decision that predates Phase 11.
**How to avoid:** In `ADD_CARD_TO_PHASE` and `MOVE_CARD_BETWEEN_PHASES` store mutations (or in the WS handlers), default `comment_count` to `card.comment_count ?? 0` before committing. The `comment_created` handler then uses `INCREMENT_CARD_COMMENT_COUNT` to keep counts accurate.
**Warning signs:** Comment count badge never appears on kanban cards; newly moved cards show no comment count even when they have comments.

### Pitfall 3: Dragging during phase_deleted — state corruption
**What goes wrong:** If the user is mid-drag when `phase_deleted` fires for the source or target phase, `CLEAR_DRAG_STATE` is needed immediately. Otherwise `draggingSourcePhaseId` references a non-existent phase, and `stopDrag` will try to move to/from a deleted phase.
**Why it happens:** Drag state is local component state that is not cleared by store mutations.
**How to avoid:** In the `phase_deleted` WS handler, check if `draggingSourcePhaseId === data.phase_id` or if the dragging card's `current_phase_id === data.phase_id`, and dispatch a store action or commit `CLEAR_DRAG_STATE` + show the "Phase was removed" toast.
**Warning signs:** Drag-drop throws 404 or 400 error after a concurrent phase deletion; card teleports back to position 0.

### Pitfall 4: Vuex Set reactivity (highlightedPhaseIds)
**What goes wrong:** `new Set([...state.set, item])` creates a new reference, which Vue 3 Proxy does detect — but in Vuex strict mode, mutating a Set in place (`state.set.add(item)`) may not trigger watchers reliably in all environments.
**Why it happens:** Vue 3 Proxy wraps the Set, but Vuex's strict mode checks for mutations via proxy interception — in-place Set mutation may pass through without triggering the strict mode check.
**How to avoid:** Use a plain object `{ [phaseId]: true }` for `highlightedPhaseIds`. Replace entire object on mutation: `state.highlightedPhaseIds = { ...state.highlightedPhaseIds, [phaseId]: true }`.
**Warning signs:** Header flash animation never triggers; computed `isHighlighted` always returns false.

### Pitfall 5: Duplicate comment append when own user submits
**What goes wrong:** When the current user posts a comment, `CardDetailPanel.onAddComment` already appends it to `this.comments` by re-fetching. Then the WS `comment_created` event arrives (the backend does NOT suppress the event for the originating user in `card_restored` — but for `comment_created`, it uses `ignore_web_socket_id`). If the socket ID is set, the sender won't receive their own event. But if socket ID is not set (race or connection restart), the comment could arrive via WS and be appended again.
**Why it happens:** The WS signal for `comment_created` passes `ignore_web_socket_id=getattr(user, "web_socket_id", None)`. If the socket ID is correctly set, no duplicate. The deduplication check (`comments.some(c => c.id === val.comment.id)`) is a safety net.
**How to avoid:** Always include the ID-based deduplication check in the `pendingComment` watcher in `CardDetailPanel`.
**Warning signs:** Comments appear twice in the thread after posting.

## Code Examples

Verified patterns from the actual codebase:

### Full realtime.js after Phase 11
```javascript
// Source: web-frontend/modules/pipe/realtime.js — current + new handlers
import debounce from 'lodash/debounce'

const debouncedReorder = debounce((store, order) => {
  store.commit('pipe/kanban/REORDER_PHASES', order)
}, 200)

export const registerRealtimeEvents = (realtime) => {
  // --- Existing 4 handlers (unchanged) ---
  realtime.registerEvent('card_phase_changed', ({ store }, data) => {
    store.commit('pipe/kanban/MOVE_CARD_BETWEEN_PHASES', {
      card: data.card,
      fromPhaseId: data.from_phase_id,
      toPhaseId: data.to_phase_id,
    })
  })

  realtime.registerEvent('card_created', ({ store }, data) => {
    store.commit('pipe/kanban/ADD_CARD_TO_PHASE', {
      card: { ...data.card, comment_count: data.card.comment_count ?? 0 },
      phaseId: data.card.current_phase_id,
    })
  })

  realtime.registerEvent('card_updated', ({ store }, data) => {
    store.commit('pipe/kanban/UPDATE_CARD', { card: data.card })
  })

  realtime.registerEvent('card_deleted', ({ store }, data) => {
    store.commit('pipe/kanban/REMOVE_CARD', { cardId: data.card_id })
  })

  // --- 6 new handlers ---
  realtime.registerEvent('phase_created', ({ store }, data) => {
    store.commit('pipe/kanban/ADD_PHASE', data.phase)
  })

  realtime.registerEvent('phase_updated', ({ store }, data) => {
    store.commit('pipe/kanban/UPDATE_PHASE', data.phase)
    store.commit('pipe/kanban/SET_PHASE_HIGHLIGHT', { phaseId: data.phase.id })
    setTimeout(() => {
      store.commit('pipe/kanban/CLEAR_PHASE_HIGHLIGHT', { phaseId: data.phase.id })
    }, 1200)
  })

  realtime.registerEvent('phase_deleted', ({ store }, data) => {
    store.commit('pipe/kanban/RELOCATE_CARDS_FROM_PHASE', { fromPhaseId: data.phase_id })
    store.commit('pipe/kanban/REMOVE_PHASE', data.phase_id)
    // Drag conflict: CLEAR_DRAG_STATE + toast dispatched from PipeKanbanBoard watcher
    store.commit('pipe/kanban/SET_DELETED_PHASE_ID', { phaseId: data.phase_id })
  })

  realtime.registerEvent('phases_reordered', ({ store }, data) => {
    debouncedReorder(store, data.order)
  })

  realtime.registerEvent('card_restored', ({ store }, data) => {
    const phases = store.getters['pipe/kanban/getPhases']
    const phaseExists = phases.some((p) => p.id === data.card.current_phase_id)
    const targetPhaseId = phaseExists
      ? data.card.current_phase_id
      : (phases[0]?.id ?? null)
    if (targetPhaseId !== null) {
      store.commit('pipe/kanban/ADD_CARD_TO_PHASE', {
        card: { ...data.card, comment_count: data.card.comment_count ?? 0 },
        phaseId: targetPhaseId,
      })
    }
  })

  realtime.registerEvent('comment_created', ({ store }, data) => {
    store.commit('pipe/kanban/INCREMENT_CARD_COMMENT_COUNT', { cardId: data.card_id })
    store.commit('pipe/kanban/SET_PENDING_COMMENT', {
      cardId: data.card_id,
      comment: data.comment,
    })
  })
}
```

### New store mutations needed in kanban.js
```javascript
// Source: web-frontend/modules/pipe/store/kanban.js — additions

// State additions
state: () => ({
  // ... existing ...
  pendingComment: null,          // { cardId, comment } | null
  highlightedPhaseIds: {},       // { [phaseId]: true }
  deletedPhaseId: null,          // phaseId of last WS-deleted phase (for drag conflict)
})

// Mutation additions
mutations: {
  // ... existing ...

  RELOCATE_CARDS_FROM_PHASE(state, { fromPhaseId }) {
    const fromStack = state.stacks[fromPhaseId]
    if (!fromStack || fromStack.results.length === 0) return
    // Find first remaining phase that is NOT the deleted one
    const fallback = state.phases.find((p) => p.id !== fromPhaseId)
    if (!fallback) return
    const toStack = state.stacks[fallback.id]
    if (!toStack) return
    toStack.results.unshift(...fromStack.results)
    toStack.count += fromStack.count
    fromStack.results = []
    fromStack.count = 0
  },

  INCREMENT_CARD_COMMENT_COUNT(state, { cardId }) {
    for (const phaseId of Object.keys(state.stacks)) {
      const stack = state.stacks[phaseId]
      const card = stack.results.find((c) => c.id === cardId)
      if (card) {
        card.comment_count = (card.comment_count || 0) + 1
        return
      }
    }
  },

  SET_PENDING_COMMENT(state, { cardId, comment }) {
    state.pendingComment = { cardId, comment }
  },

  CLEAR_PENDING_COMMENT(state) {
    state.pendingComment = null
  },

  SET_PHASE_HIGHLIGHT(state, { phaseId }) {
    state.highlightedPhaseIds = { ...state.highlightedPhaseIds, [phaseId]: true }
  },

  CLEAR_PHASE_HIGHLIGHT(state, { phaseId }) {
    const next = { ...state.highlightedPhaseIds }
    delete next[phaseId]
    state.highlightedPhaseIds = next
  },

  SET_DELETED_PHASE_ID(state, { phaseId }) {
    state.deletedPhaseId = phaseId
  },

  CLEAR_DELETED_PHASE_ID(state) {
    state.deletedPhaseId = null
  },
}
```

### CardDetailPanel.vue additions
```javascript
// Source: web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue
computed: {
  pendingComment() {
    return this.$store.state['pipe/kanban'].pendingComment
  }
},
watch: {
  pendingComment(val) {
    if (val && val.cardId === this.cardId) {
      const exists = this.comments.some((c) => c.id === val.comment.id)
      if (!exists) {
        this.comments = [...this.comments, val.comment]
      }
      this.$store.commit('pipe/kanban/CLEAR_PENDING_COMMENT')
    }
  }
}
```

### PipeKanbanBoard.vue additions — drag conflict + phase highlight
```javascript
// Source: web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
computed: {
  deletedPhaseId() {
    return this.$store.state['pipe/kanban'].deletedPhaseId
  }
},
watch: {
  deletedPhaseId(phaseId) {
    if (!phaseId) return
    const dragging = this.$store.getters['pipe/kanban/getDraggingCard']
    const sourcePhaseId = this.$store.state['pipe/kanban']?.draggingSourcePhaseId
    if (dragging && (sourcePhaseId === phaseId || dragging.current_phase_id === phaseId)) {
      this.cancelDrag()
      this.$store.commit('pipe/kanban/CLEAR_DRAG_STATE')
      this.$store.dispatch('toast/error', {
        title: 'Phase removed',
        message: 'The phase was removed by another user.',
      })
    }
    this.$store.commit('pipe/kanban/CLEAR_DELETED_PHASE_ID')
  }
}
```

### PhaseColumn.vue — header highlight
```javascript
// Source: web-frontend/modules/pipe/components/kanban/PhaseColumn.vue
computed: {
  isHighlighted() {
    return !!this.$store.state['pipe/kanban'].highlightedPhaseIds?.[this.phase.id]
  }
},
// Template:
// :class="{ 'phase-column__header--highlighted': isHighlighted }"
```
```css
/* In PhaseColumn.vue <style scoped> */
.phase-column__header--highlighted {
  animation: headerFlash 1.2s ease-out;
}
@keyframes headerFlash {
  0%   { background: rgba(13, 148, 136, 0.15); }
  60%  { background: rgba(13, 148, 136, 0.08); }
  100% { background: transparent; }
}
```

### TransitionGroup for column enter/leave animations
```html
<!-- In PipeKanbanBoard.vue template, replace the v-for block -->
<TransitionGroup name="phase-col" tag="div" class="kanban-board__cols-wrapper">
  <PhaseColumn
    v-for="phase in phases"
    :key="phase.id"
    :phase="phase"
    ...
  />
</TransitionGroup>
```
```css
/* In PipeKanbanBoard.vue <style scoped> */
.phase-col-enter-active {
  animation: columnSlideIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
}
.phase-col-leave-active {
  animation: columnSlideOut 0.35s ease-in both;
  pointer-events: none;
}
.phase-col-leave-to {
  opacity: 0;
  transform: scale(0.94) translateY(12px);
  filter: blur(4px);
}
@keyframes columnSlideOut {
  0%   { opacity: 1; transform: scale(1) translateY(0); filter: blur(0); }
  100% { opacity: 0; transform: scale(0.94) translateY(12px); filter: blur(4px); }
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Re-fetch board on all WS events | Local Vuex mutation per event | Phase 7 established this pattern | Zero flicker, instant updates |
| No phase lifecycle handlers | ADD_PHASE/REMOVE_PHASE/REORDER/UPDATE already in store | Phase 7 (kanban.js written with forward compatibility) | Phase 11 only needs realtime.js wiring |

**Key discovery:** The store already has `ADD_PHASE`, `REMOVE_PHASE`, `REORDER_PHASES`, and `UPDATE_PHASE` mutations. These were written in Phase 7 to serve local user actions (create/delete/reorder via the UI). Phase 11 re-uses these exact mutations for remote WS events — the store was already designed for this.

## Open Questions

1. **Should `phases_reordered` data.order be an array of IDs or an array of phase objects?**
   - What we know: The backend signal sends `order` from the `reorder_phases` handler, which is the `phase_ids` list passed to `order_objects()`.
   - What's confirmed: `ws/signals.py` line 93: `"order": order` where `order` is the list of integer phase IDs. The `REORDER_PHASES` mutation accepts `phaseIds` (array of integers). They match.
   - Recommendation: No action needed — they match. Confirmed by reading `ws/signals.py`.

2. **Does `card_restored` include `comment_count` in the WS payload?**
   - What we know: The signal uses `CardSerializer` which does NOT have `comment_count`. The card is delivered without a comment count.
   - What's unclear: Whether restored cards typically have comments (they do — they're restored from trash after being active).
   - Recommendation: Default `comment_count` to `0` on restore. The actual count will be inaccurate until the user opens the card or refreshes. This is an accepted limitation (restoration is rare, badge is cosmetic).

3. **TransitionGroup layout impact — does wrapping in a div break the flexbox layout?**
   - What we know: The board uses `display: flex; gap: 16px;` on `.kanban-board`. Adding a `<TransitionGroup tag="div">` wrapper inside would break the flex layout.
   - Recommendation: Use `tag="template"` (renders no DOM element) — this is supported in Vue 3's TransitionGroup. Or apply the flex styles to the TransitionGroup's element by passing `class="kanban-board__cols-wrapper"` with the same flex styles.

## Sources

### Primary (HIGH confidence)
- Codebase: `web-frontend/modules/pipe/realtime.js` — existing 4 handler pattern
- Codebase: `web-frontend/modules/pipe/store/kanban.js` — all existing mutations confirmed
- Codebase: `backend/src/baserow/contrib/pipe/ws/signals.py` — all 10 event types + payloads confirmed
- Codebase: `backend/src/baserow/contrib/pipe/api/cards/serializers.py` — `CardSerializer` fields confirmed (no `comment_count`)
- Codebase: `backend/src/baserow/contrib/pipe/api/kanban/serializers.py` — `KanbanCardSerializer` has `comment_count`
- Codebase: `web-frontend/modules/database/realtime.js` — authoritative example of `registerEvent` pattern

### Secondary (MEDIUM confidence)
- Vue 3 docs: TransitionGroup with `tag="template"` — verified as supported in Vue 3, not in Vue 2
- Vue 3 docs: Proxy-based reactivity for plain objects — replacing object reference triggers watchers reliably

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all patterns directly observed in production codebase
- Architecture: HIGH — store mutations already exist; only wiring needed
- Pitfalls: HIGH — `comment_count` mismatch confirmed by reading both serializers; RELOCATE before REMOVE is a logic requirement verified by store structure

**Research date:** 2026-02-27
**Valid until:** 2026-03-29 (stable patterns, no fast-moving dependencies)
