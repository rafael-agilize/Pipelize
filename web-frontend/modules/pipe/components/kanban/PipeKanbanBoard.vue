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
        :can-create-card="phase.id === firstPhaseId"
        @card-down="onCardDown"
        @card-created="onCardCreated"
        @filter-by-assignee="onFilterByAssignee"
        @column-drag-start="onColumnDown"
        @phase-renamed="onPhaseRenamed"
      />

      <!-- Column reorder drop indicator -->
      <div
        v-if="colDragState && colDragState.started"
        ref="colDropIndicator"
        class="kanban-board__col-drop-indicator"
      ></div>

      <!-- Add phase column -->
      <div class="kanban-board__add-phase">
        <div v-if="addingPhase" class="kanban-board__add-phase-form">
          <input
            ref="addPhaseInput"
            v-model="newPhaseName"
            class="kanban-board__add-phase-input"
            :placeholder="$t('kanban.phaseNamePlaceholder')"
            @keydown.enter="submitNewPhase"
            @keydown.escape="cancelAddPhase"
          />
          <div class="kanban-board__add-phase-actions">
            <button
              class="kanban-board__add-phase-confirm"
              :disabled="!newPhaseName.trim() || creatingPhase"
              @click="submitNewPhase"
            >
              {{ creatingPhase ? '...' : '✓' }}
            </button>
            <button
              class="kanban-board__add-phase-cancel"
              @click="cancelAddPhase"
            >
              ✕
            </button>
          </div>
        </div>
        <button
          v-else
          class="kanban-board__add-phase-btn"
          @click="startAddPhase"
        >
          <span class="kanban-board__add-phase-icon">+</span>
          {{ $t('kanban.addPhase') }}
        </button>
      </div>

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

      // Column drag state (separate from card drag)
      colDragState: null,

      // Selected card for detail panel
      selectedCardId: null,

      // Rule fill modal data (when drag blocked by phase rule)
      ruleFillData: null,

      // Add phase form state
      addingPhase: false,
      newPhaseName: '',
      creatingPhase: false,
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

    firstPhaseId() {
      return this.phases.length > 0 ? this.phases[0].id : null
    },
  },

  async mounted() {
    await this.$store.dispatch('pipe/kanban/fetchBoard', {
      pipeId: Number(this.pipeId),
    })
  },

  beforeDestroy() {
    this.cleanupDragListeners()
    this.cleanupColDragListeners()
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

    onCardCreated(card) {
      // Open the newly created card in the detail panel
      this.selectedCardId = card.id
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

    onPhaseRenamed({ phaseId, name }) {
      this.$store.dispatch('pipe/kanban/updatePhase', {
        phaseId,
        data: { name },
      })
    },

    // -----------------------------------------------------------------------
    // Column drag engine — separate from card drag
    // -----------------------------------------------------------------------

    onColumnDown(event, phase) {
      if (event.button !== 0) return
      event.preventDefault()

      const columnEl = event.target.closest('.phase-column')
      if (!columnEl) return

      this.colDragState = {
        phase,
        startX: event.clientX,
        startY: event.clientY,
        columnEl,
        clone: null,
        started: false,
        insertIndex: -1,
      }

      document.addEventListener('mousemove', this.onColumnMove)
      document.addEventListener('mouseup', this.onColumnUp)
    },

    onColumnMove(event) {
      if (!this.colDragState) return

      const dx = event.clientX - this.colDragState.startX
      const distance = Math.abs(dx)

      if (!this.colDragState.started && distance > 5) {
        this.colDragState.started = true

        const el = this.colDragState.columnEl
        const rect = el.getBoundingClientRect()
        const clone = el.cloneNode(true)
        clone.style.cssText = `
          position: fixed;
          left: ${rect.left}px;
          top: ${rect.top}px;
          width: ${rect.width}px;
          height: ${rect.height}px;
          z-index: 9999;
          pointer-events: none;
          opacity: 0.75;
          box-shadow: 0 12px 32px rgba(0,0,0,0.18);
          border-radius: 14px;
          transition: none;
        `
        document.body.appendChild(clone)
        this.colDragState.clone = clone
        this.colDragState.offsetX = event.clientX - rect.left

        // Dim the source column
        el.style.opacity = '0.3'
      }

      if (this.colDragState.started && this.colDragState.clone) {
        this.colDragState.clone.style.left =
          event.clientX - (this.colDragState.offsetX || 0) + 'px'

        // Calculate insert position based on column midpoints
        this.updateColDropIndicator(event.clientX)
      }
    },

    updateColDropIndicator(cursorX) {
      const boardEl = this.$refs.boardEl
      if (!boardEl) return

      const columns = boardEl.querySelectorAll('.phase-column')
      const indicator = this.$refs.colDropIndicator
      if (!indicator) return

      let insertIndex = this.phases.length
      let indicatorLeft = null

      for (let i = 0; i < columns.length; i++) {
        const rect = columns[i].getBoundingClientRect()
        const midX = rect.left + rect.width / 2

        if (cursorX < midX) {
          insertIndex = i
          indicatorLeft = rect.left - 12
          break
        }
      }

      if (indicatorLeft === null && columns.length > 0) {
        const lastRect = columns[columns.length - 1].getBoundingClientRect()
        indicatorLeft = lastRect.right + 8
      }

      this.colDragState.insertIndex = insertIndex

      if (indicatorLeft !== null) {
        indicator.style.left = indicatorLeft + 'px'
        indicator.style.top = columns[0]?.getBoundingClientRect().top + 'px'
        indicator.style.height =
          columns[0]?.getBoundingClientRect().height + 'px'
        indicator.style.display = 'block'
      }
    },

    async onColumnUp() {
      if (!this.colDragState) return

      const { phase, started, insertIndex } = this.colDragState

      // Clean up DOM
      if (this.colDragState.clone) {
        document.body.removeChild(this.colDragState.clone)
      }
      if (this.colDragState.columnEl) {
        this.colDragState.columnEl.style.opacity = ''
      }
      const indicator = this.$refs.colDropIndicator
      if (indicator) {
        indicator.style.display = 'none'
      }

      this.cleanupColDragListeners()

      if (!started || insertIndex < 0) {
        this.colDragState = null
        return
      }

      // Build new phase ID order
      const currentIds = this.phases.map((p) => p.id)
      const draggedId = phase.id
      const fromIndex = currentIds.indexOf(draggedId)

      if (fromIndex === insertIndex || fromIndex + 1 === insertIndex) {
        // No actual change
        this.colDragState = null
        return
      }

      // Remove from old position, insert at new position
      const newIds = currentIds.filter((id) => id !== draggedId)
      const adjustedIndex =
        insertIndex > fromIndex ? insertIndex - 1 : insertIndex
      newIds.splice(adjustedIndex, 0, draggedId)

      this.colDragState = null

      try {
        await this.$store.dispatch('pipe/kanban/reorderPhases', {
          phaseIds: newIds,
        })
      } catch {
        this.$store.dispatch('toast/error', {
          title: 'Reorder failed',
          message: 'Could not reorder phases. Please try again.',
        })
      }
    },

    cleanupColDragListeners() {
      document.removeEventListener('mousemove', this.onColumnMove)
      document.removeEventListener('mouseup', this.onColumnUp)
    },

    // -----------------------------------------------------------------------
    // Add phase
    // -----------------------------------------------------------------------

    startAddPhase() {
      this.addingPhase = true
      this.newPhaseName = ''
      this.$nextTick(() => {
        this.$refs.addPhaseInput?.focus()
      })
    },

    cancelAddPhase() {
      this.addingPhase = false
      this.newPhaseName = ''
    },

    async submitNewPhase() {
      const name = this.newPhaseName.trim()
      if (!name || this.creatingPhase) return

      this.creatingPhase = true
      try {
        await this.$store.dispatch('pipe/kanban/createPhase', { name })
        this.newPhaseName = ''
        this.addingPhase = false
      } catch {
        this.$store.dispatch('toast/error', {
          title: 'Create failed',
          message: 'Could not create phase. Please try again.',
        })
      } finally {
        this.creatingPhase = false
      }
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
  background: #f4f5f7;
}

.kanban-board {
  display: flex;
  gap: 20px;
  padding: 24px;
  overflow-x: auto;
  flex: 1;
  align-items: flex-start;
  scroll-behavior: smooth;
}

/* Custom scrollbar for the board */
.kanban-board::-webkit-scrollbar {
  height: 8px;
}

.kanban-board::-webkit-scrollbar-track {
  background: transparent;
}

.kanban-board::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.12);
  border-radius: 4px;
}

.kanban-board::-webkit-scrollbar-thumb:hover {
  background: rgba(0, 0, 0, 0.2);
}

.kanban-board--loading {
  overflow: hidden;
}

.kanban-board__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 64px;
  color: #9ca3af;
  font-size: 1.4rem;
  font-weight: 450;
  letter-spacing: -0.01em;
}

/* Loading skeleton */
.kanban-board__skeleton-column {
  width: 320px;
  min-width: 320px;
  background: rgba(255, 255, 255, 0.6);
  border-radius: 14px;
  padding: 16px;
}

.kanban-board__skeleton-header {
  height: 22px;
  width: 60%;
  background: linear-gradient(90deg, #e8eaed 0%, #f3f4f6 50%, #e8eaed 100%);
  background-size: 200% 100%;
  border-radius: 6px;
  margin-bottom: 16px;
  animation: shimmer 1.8s ease-in-out infinite;
}

.kanban-board__skeleton-card {
  height: 80px;
  background: linear-gradient(90deg, #ffffff 0%, #f8f9fa 50%, #ffffff 100%);
  background-size: 200% 100%;
  border-radius: 10px;
  margin-bottom: 10px;
  border: 1px solid rgba(0, 0, 0, 0.04);
  animation: shimmer 1.8s ease-in-out infinite;
}

.kanban-board__skeleton-card:nth-child(2) {
  animation-delay: 0.1s;
}
.kanban-board__skeleton-card:nth-child(3) {
  animation-delay: 0.2s;
}
.kanban-board__skeleton-card:nth-child(4) {
  animation-delay: 0.3s;
}

@keyframes shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

/* Column drop indicator */
.kanban-board__col-drop-indicator {
  display: none;
  position: fixed;
  width: 3px;
  background: #7c3aed;
  border-radius: 2px;
  z-index: 9998;
  pointer-events: none;
  box-shadow: 0 0 8px rgba(124, 58, 237, 0.4);
}

/* Add phase column */
.kanban-board__add-phase {
  min-width: 280px;
  flex-shrink: 0;
  display: flex;
  align-items: flex-start;
  padding-top: 4px;
}

.kanban-board__add-phase-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 14px 18px;
  background: rgba(255, 255, 255, 0.3);
  border: 2px dashed rgba(0, 0, 0, 0.1);
  border-radius: 14px;
  color: #9ca3af;
  font-size: 1.3rem;
  font-weight: 550;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, color 0.15s;
}

.kanban-board__add-phase-btn:hover {
  background: rgba(255, 255, 255, 0.6);
  border-color: #7c3aed;
  color: #7c3aed;
}

.kanban-board__add-phase-icon {
  font-size: 1.6rem;
  font-weight: 400;
  line-height: 1;
}

.kanban-board__add-phase-form {
  width: 100%;
  background: rgba(255, 255, 255, 0.7);
  border: 2px solid #7c3aed;
  border-radius: 14px;
  padding: 14px;
}

.kanban-board__add-phase-input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 1.3rem;
  font-weight: 550;
  color: #1a1d21;
  outline: none;
  margin-bottom: 10px;
}

.kanban-board__add-phase-input:focus {
  border-color: #7c3aed;
  box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.15);
}

.kanban-board__add-phase-actions {
  display: flex;
  gap: 6px;
}

.kanban-board__add-phase-confirm {
  flex: 1;
  padding: 6px 12px;
  background: #7c3aed;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}

.kanban-board__add-phase-confirm:hover {
  background: #6d28d9;
}

.kanban-board__add-phase-confirm:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.kanban-board__add-phase-cancel {
  padding: 6px 12px;
  background: transparent;
  color: #9ca3af;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 1.2rem;
  cursor: pointer;
  transition: background 0.15s;
}

.kanban-board__add-phase-cancel:hover {
  background: #f3f4f6;
}
</style>
