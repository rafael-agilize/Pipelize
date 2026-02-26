<template>
  <div class="kanban-board-wrapper">
    <!-- Filter bar -->
    <KanbanFilterBar />

    <!-- Loading skeleton -->
    <div v-if="boardLoading" class="kanban-board kanban-board--loading">
      <div
        v-for="i in 3"
        :key="i"
        class="kanban-board__skeleton-column"
      >
        <div class="kanban-board__skeleton-header"></div>
        <div
          v-for="j in 4"
          :key="j"
          class="kanban-board__skeleton-card"
        ></div>
      </div>
    </div>

    <!-- Board -->
    <div
      v-else
      ref="boardEl"
      v-auto-scroll="{
        orientation: 'horizontal',
        speed: 6,
        enabled: () => isDragging,
        scrollElement: () => $refs.boardEl,
      }"
      class="kanban-board"
    >
      <PhaseColumn
        v-for="phase in phases"
        :key="phase.id"
        :phase="phase"
        :stack="getStack(phase.id)"
        @card-down="onCardDown"
        @filter-by-assignee="onFilterByAssignee"
      />

      <!-- Ghost placeholder when no phases -->
      <div v-if="phases.length === 0" class="kanban-board__empty">
        <p>No phases found for this pipe.</p>
      </div>
    </div>

    <!-- Card detail panel — slides in from right, board stays visible -->
    <CardDetailPanel
      v-if="selectedCardId"
      :card-id="selectedCardId"
      :pipe-id="pipeId"
      @close="selectedCardId = null"
    />

    <!-- Rule fill modal — z-index 200, above detail panel -->
    <RuleFillModal
      v-if="ruleFillData"
      :card="ruleFillData.card"
      :target-phase-id="ruleFillData.targetPhaseId"
      :target-phase-name="ruleFillData.targetPhaseName"
      :missing-fields="ruleFillData.missingFields"
      @close="ruleFillData = null"
      @moved="onRuleFillMoved"
    />
  </div>
</template>

<script>
import KanbanFilterBar from '@baserow/modules/pipe/components/kanban/KanbanFilterBar'
import PhaseColumn from '@baserow/modules/pipe/components/kanban/PhaseColumn'
import CardDetailPanel from '@baserow/modules/pipe/components/kanban/CardDetailPanel'
import RuleFillModal from '@baserow/modules/pipe/components/kanban/RuleFillModal'
import autoScrollDirective from '@baserow/modules/core/directives/autoScroll'

export default {
  name: 'PipeKanbanBoard',
  components: { KanbanFilterBar, PhaseColumn, CardDetailPanel, RuleFillModal },

  directives: {
    autoScroll: autoScrollDirective,
  },

  props: {
    pipeId: {
      type: [Number, String],
      required: true,
    },
  },

  data() {
    return {
      // Drag state tracked locally for DOM clone management
      dragState: null,
      // { card, sourcePhaseId, startX, startY, clone, started }

      // Selected card for detail panel
      selectedCardId: null,

      // Rule fill modal data (when drag blocked by phase rule)
      ruleFillData: null,
    }
  },

  computed: {
    phases() {
      return this.$store.getters['pipe/kanban/getPhases']
    },

    boardLoading() {
      return this.$store.getters['pipe/kanban/isBoardLoading']
    },

    isDragging() {
      return this.$store.getters['pipe/kanban/getDraggingCard'] !== null
    },
  },

  async mounted() {
    await this.$store.dispatch('pipe/kanban/fetchBoard', {
      pipeId: Number(this.pipeId),
    })
  },

  beforeDestroy() {
    this.cleanupDragListeners()
  },

  methods: {
    getStack(phaseId) {
      return this.$store.getters['pipe/kanban/getStack'](phaseId)
    },

    // -----------------------------------------------------------------------
    // Drag engine — mirrors premium KanbanViewStack.vue mousedown pattern
    // -----------------------------------------------------------------------

    onCardDown(event, card, sourcePhaseId) {
      if (event.button !== 0) return

      // Prevent text selection during drag
      event.preventDefault()

      this.dragState = {
        card,
        sourcePhaseId,
        startX: event.clientX,
        startY: event.clientY,
        cardEl: event.currentTarget,
        clone: null,
        started: false,
      }

      // Add global listeners
      document.addEventListener('mousemove', this.onMouseMove)
      document.addEventListener('mouseup', this.onMouseUp)
    },

    onMouseMove(event) {
      if (!this.dragState) return

      const dx = event.clientX - this.dragState.startX
      const dy = event.clientY - this.dragState.startY
      const distance = Math.sqrt(dx * dx + dy * dy)

      if (!this.dragState.started && distance > 3) {
        // Threshold crossed — start the actual drag
        this.dragState.started = true

        // Dispatch Vuex start drag
        this.$store.dispatch('pipe/kanban/startDrag', {
          card: this.dragState.card,
          sourcePhaseId: this.dragState.sourcePhaseId,
        })

        // Create DOM clone
        const cardEl = event.target.closest('.pipe-card')
        if (cardEl) {
          const rect = cardEl.getBoundingClientRect()
          const clone = cardEl.cloneNode(true)
          clone.style.cssText = `
            position: fixed;
            left: ${rect.left}px;
            top: ${rect.top}px;
            width: ${rect.width}px;
            z-index: 9999;
            pointer-events: none;
            opacity: 0.85;
            box-shadow: 0 8px 24px rgba(0,0,0,0.2);
            border-radius: 6px;
            transform: rotate(2deg);
            transition: none;
          `
          document.body.appendChild(clone)
          this.dragState.clone = clone
          this.dragState.offsetX = event.clientX - rect.left
          this.dragState.offsetY = event.clientY - rect.top
        }
      }

      // Update clone position on every mousemove
      if (this.dragState.started && this.dragState.clone) {
        this.dragState.clone.style.left =
          event.clientX - (this.dragState.offsetX || 0) + 'px'
        this.dragState.clone.style.top =
          event.clientY - (this.dragState.offsetY || 0) + 'px'
      }
    },

    async onMouseUp(event) {
      if (!this.dragState) return

      const { card, sourcePhaseId, started } = this.dragState

      // CRITICAL: Always clean up DOM clone and listeners BEFORE any async ops
      this.cancelDrag()

      if (!started) {
        // Click (no significant movement) — open card detail panel
        this.selectedCardId = card.id
        return
      }

      // Determine target phase from element under cursor
      const targetPhaseId = this.getPhaseIdFromPoint(event.clientX, event.clientY)

      if (!targetPhaseId || targetPhaseId === sourcePhaseId) {
        // No valid target or same column — clear drag state
        this.$store.commit('pipe/kanban/CLEAR_DRAG_STATE')
        return
      }

      try {
        await this.$store.dispatch('pipe/kanban/stopDrag', { targetPhaseId })
      } catch (error) {
        // Drag failed — show toast error
        const errCode = error?.response?.data?.error
        const detail = error?.response?.data?.detail

        if (errCode === 'ERROR_PHASE_RULE_VIOLATION') {
          const missingFields = error?.response?.data?.missing_fields || []
          const targetPhase = this.phases.find((p) => p.id === targetPhaseId)
          // CRITICAL (Pitfall 4): cancelDrag() was already called above BEFORE this
          // modal data is set — no cursor/event conflicts
          this.ruleFillData = {
            card,
            targetPhaseId,
            targetPhaseName: targetPhase?.name || `Phase ${targetPhaseId}`,
            missingFields,
          }
        } else {
          const msg = detail || this.$t('kanban.moveError')
          this.$store.dispatch('toast/error', {
            title: this.$t('kanban.dragError', { reason: '' }),
            message: msg,
          })
        }

        // Always ensure drag state is cleared after error
        this.$store.commit('pipe/kanban/CLEAR_DRAG_STATE')
      }
    },

    /**
     * Clean up DOM clone and remove global event listeners.
     * MUST be called before any modal or async operation.
     */
    cancelDrag() {
      if (this.dragState?.clone) {
        document.body.removeChild(this.dragState.clone)
      }
      this.cleanupDragListeners()
      this.dragState = null
    },

    cleanupDragListeners() {
      document.removeEventListener('mousemove', this.onMouseMove)
      document.removeEventListener('mouseup', this.onMouseUp)
    },

    /**
     * Find which phase column is under the given screen coordinates.
     * Uses elementFromPoint and walks up the DOM to find a phase-column.
     */
    getPhaseIdFromPoint(x, y) {
      const el = document.elementFromPoint(x, y)
      if (!el) return null

      // Walk up DOM tree to find a PhaseColumn wrapper
      let current = el
      while (current && current !== document.body) {
        // PhaseColumn root has data-phase-id attribute OR we match by class
        if (current.dataset && current.dataset.phaseId) {
          return Number(current.dataset.phaseId)
        }
        current = current.parentElement
      }

      return null
    },

    onRuleFillMoved(card) {
      // Card was successfully moved via rule-fill modal — close modal
      // (store is already updated by RuleFillModal.submit via MOVE_CARD_BETWEEN_PHASES)
      this.ruleFillData = null
    },

    onFilterByAssignee(assigneeValue) {
      const filters = assigneeValue
        ? { 'filter__assignee': assigneeValue }
        : {}
      this.$store.dispatch('pipe/kanban/applyFilters', {
        filters,
        orderBy: 'order',
      })
    },
  },
}
</script>

<style scoped>
.kanban-board-wrapper {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.kanban-board {
  display: flex;
  gap: 16px;
  padding: 16px;
  overflow-x: auto;
  flex: 1;
  align-items: flex-start;
}

.kanban-board--loading {
  overflow: hidden;
}

.kanban-board__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 48px;
  color: var(--color-neutral-400, #9ca3af);
  font-size: 0.9rem;
}

/* Loading skeleton */
.kanban-board__skeleton-column {
  width: 280px;
  min-width: 280px;
  background: var(--color-neutral-100, #f3f4f6);
  border-radius: 8px;
  padding: 12px;
}

.kanban-board__skeleton-header {
  height: 20px;
  background: var(--color-neutral-200, #e5e7eb);
  border-radius: 4px;
  margin-bottom: 12px;
  animation: pulse 1.5s ease-in-out infinite;
}

.kanban-board__skeleton-card {
  height: 72px;
  background: #ffffff;
  border-radius: 6px;
  margin-bottom: 8px;
  border: 1px solid var(--color-neutral-200, #e5e7eb);
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}
</style>
