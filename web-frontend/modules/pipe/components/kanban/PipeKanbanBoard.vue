<template>
  <div class="kanban-board-wrapper">
    <!-- Filter bar -->
    <KanbanFilterBar @open-settings="showSettings = true" />

    <!-- Loading skeleton -->
    <div v-if="boardLoading" class="kanban-board kanban-board--loading">
      <div
        v-for="i in 3"
        :key="i"
        class="kanban-board__skeleton-column"
        :style="{ animationDelay: `${(i - 1) * 0.12}s` }"
      >
        <div class="kanban-board__skeleton-header"></div>
        <div
          v-for="j in 4"
          :key="j"
          class="kanban-board__skeleton-card"
          :style="{ animationDelay: `${(i - 1) * 0.12 + j * 0.06}s` }"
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
      <TransitionGroup
        name="phase-col"
        tag="div"
        class="kanban-board__cols-wrapper"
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
          @manage-rules="onManageRules"
        />
      </TransitionGroup>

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
              {{ creatingPhase ? '...' : 'Add' }}
            </button>
            <button
              class="kanban-board__add-phase-cancel"
              @click="cancelAddPhase"
            >
              Cancel
            </button>
          </div>
        </div>
        <button
          v-else
          class="kanban-board__add-phase-btn"
          @click="startAddPhase"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
            <path d="M12 5v14M5 12h14"/>
          </svg>
          {{ $t('kanban.addPhase') }}
        </button>
      </div>

      <!-- Ghost placeholder when no phases -->
      <div v-if="phases.length === 0" class="kanban-board__empty">
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" style="opacity: 0.3; margin-bottom: 12px;">
          <rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>
        </svg>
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

    <!-- Pipe settings modal — z-index 200, above detail panel -->
    <PipeSettingsModal
      v-if="showSettings"
      :pipe-id="pipeId"
      @close="showSettings = false"
    />

    <!-- Phase rules modal — z-index 200, opens from phase kebab menu -->
    <PhaseRulesModal
      v-if="rulesPhase"
      :phase="rulesPhase"
      :pipe-id="pipeId"
      @close="rulesPhase = null"
    />
  </div>
</template>

<script>
import KanbanFilterBar from '@baserow/modules/pipe/components/kanban/KanbanFilterBar'
import PhaseColumn from '@baserow/modules/pipe/components/kanban/PhaseColumn'
import CardDetailPanel from '@baserow/modules/pipe/components/kanban/CardDetailPanel'
import RuleFillModal from '@baserow/modules/pipe/components/kanban/RuleFillModal'
import PipeSettingsModal from '@baserow/modules/pipe/components/kanban/PipeSettingsModal'
import PhaseRulesModal from '@baserow/modules/pipe/components/kanban/PhaseRulesModal'
import autoScrollDirective from '@baserow/modules/core/directives/autoScroll'

export default {
  name: 'PipeKanbanBoard',
  components: { KanbanFilterBar, PhaseColumn, CardDetailPanel, RuleFillModal, PipeSettingsModal, PhaseRulesModal },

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
      dragState: null,
      colDragState: null,
      selectedCardId: null,
      ruleFillData: null,
      showSettings: false,
      rulesPhase: null,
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

    deletedPhaseId() {
      return this.$store.state['pipe/kanban'].deletedPhaseId
    },
  },

  watch: {
    deletedPhaseId(phaseId) {
      if (!phaseId) return

      const draggingCard = this.$store.state['pipe/kanban'].draggingCard
      const draggingSourcePhaseId = this.$store.state['pipe/kanban'].draggingSourcePhaseId

      if (
        draggingCard &&
        (draggingSourcePhaseId === phaseId || draggingCard.current_phase_id === phaseId)
      ) {
        this.cancelDrag()
        this.$store.commit('pipe/kanban/CLEAR_DRAG_STATE')
        this.$store.dispatch('toast/error', {
          title: 'Phase removed',
          message: 'The phase was removed by another user.',
        })
      }

      this.$store.commit('pipe/kanban/CLEAR_DELETED_PHASE_ID')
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

    onCardDown(event, card, sourcePhaseId) {
      if (event.button !== 0) return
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

      document.addEventListener('mousemove', this.onMouseMove)
      document.addEventListener('mouseup', this.onMouseUp)
    },

    onMouseMove(event) {
      if (!this.dragState) return

      const dx = event.clientX - this.dragState.startX
      const dy = event.clientY - this.dragState.startY
      const distance = Math.sqrt(dx * dx + dy * dy)

      if (!this.dragState.started && distance > 3) {
        this.dragState.started = true

        this.$store.dispatch('pipe/kanban/startDrag', {
          card: this.dragState.card,
          sourcePhaseId: this.dragState.sourcePhaseId,
        })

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
            opacity: 0.9;
            box-shadow: 0 12px 32px rgba(15, 23, 42, 0.18), 0 4px 8px rgba(15, 23, 42, 0.08);
            border-radius: 10px;
            transform: rotate(1.5deg) scale(1.02);
            transition: none;
          `
          document.body.appendChild(clone)
          this.dragState.clone = clone
          this.dragState.offsetX = event.clientX - rect.left
          this.dragState.offsetY = event.clientY - rect.top
        }
      }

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

      this.cancelDrag()

      if (!started) {
        this.selectedCardId = card.id
        return
      }

      const targetPhaseId = this.getPhaseIdFromPoint(event.clientX, event.clientY)

      if (!targetPhaseId || targetPhaseId === sourcePhaseId) {
        this.$store.commit('pipe/kanban/CLEAR_DRAG_STATE')
        return
      }

      try {
        await this.$store.dispatch('pipe/kanban/stopDrag', { targetPhaseId })
      } catch (error) {
        const errCode = error?.response?.data?.error
        const detail = error?.response?.data?.detail

        if (errCode === 'ERROR_PHASE_RULE_VIOLATION') {
          const missingFields = error?.response?.data?.failed_rules || []
          const targetPhase = this.phases.find((p) => p.id === targetPhaseId)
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

        this.$store.commit('pipe/kanban/CLEAR_DRAG_STATE')
      }
    },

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

    getPhaseIdFromPoint(x, y) {
      const el = document.elementFromPoint(x, y)
      if (!el) return null

      let current = el
      while (current && current !== document.body) {
        if (current.dataset && current.dataset.phaseId) {
          return Number(current.dataset.phaseId)
        }
        current = current.parentElement
      }

      return null
    },

    onRuleFillMoved(card) {
      this.ruleFillData = null
    },

    onCardCreated(card) {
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

    onManageRules(phase) {
      this.rulesPhase = phase
    },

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
          opacity: 0.8;
          box-shadow: 0 16px 40px rgba(15, 23, 42, 0.16);
          border-radius: 12px;
          transition: none;
        `
        document.body.appendChild(clone)
        this.colDragState.clone = clone
        this.colDragState.offsetX = event.clientX - rect.left

        el.style.opacity = '0.3'
      }

      if (this.colDragState.started && this.colDragState.clone) {
        this.colDragState.clone.style.left =
          event.clientX - (this.colDragState.offsetX || 0) + 'px'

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
          indicatorLeft = rect.left - 10
          break
        }
      }

      if (indicatorLeft === null && columns.length > 0) {
        const lastRect = columns[columns.length - 1].getBoundingClientRect()
        indicatorLeft = lastRect.right + 6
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

      const currentIds = this.phases.map((p) => p.id)
      const draggedId = phase.id
      const fromIndex = currentIds.indexOf(draggedId)

      if (fromIndex === insertIndex || fromIndex + 1 === insertIndex) {
        this.colDragState = null
        return
      }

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
  background: #eef1f6;
}

.kanban-board {
  display: flex;
  gap: 16px;
  padding: 20px 24px 24px;
  overflow-x: auto;
  flex: 1;
  align-items: flex-start;
  scroll-behavior: smooth;
}

.kanban-board::-webkit-scrollbar {
  height: 6px;
}

.kanban-board::-webkit-scrollbar-track {
  background: transparent;
}

.kanban-board::-webkit-scrollbar-thumb {
  background: rgba(15, 23, 42, 0.1);
  border-radius: 3px;
}

.kanban-board::-webkit-scrollbar-thumb:hover {
  background: rgba(15, 23, 42, 0.18);
}

.kanban-board--loading {
  overflow: hidden;
}

/* TransitionGroup wrapper — inherits board flex layout */
.kanban-board__cols-wrapper {
  display: contents;
}

/* TransitionGroup column animations */
.phase-col-enter-active {
  animation: columnSlideIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
}

.phase-col-leave-active {
  animation: columnSlideOut 0.35s ease-in both;
  pointer-events: none;
}

@keyframes columnSlideOut {
  0%   { opacity: 1; transform: scale(1) translateY(0); }
  100% { opacity: 0; transform: scale(0.94) translateY(12px); }
}

.phase-col-move {
  transition: transform 0.4s ease;
}

@keyframes columnSlideIn {
  0% {
    opacity: 0;
    transform: translateY(30px) scale(0.96) perspective(800px) rotateX(4deg);
    filter: blur(6px);
  }
  60% {
    opacity: 1;
    transform: translateY(-3px) scale(1.005) perspective(800px) rotateX(0deg);
    filter: blur(0px);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1) perspective(800px) rotateX(0deg);
    filter: blur(0px);
  }
}

.kanban-board__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 64px;
  color: #94a3b8;
  font-size: 1.35rem;
  font-weight: 450;
  letter-spacing: -0.01em;
  animation: emptyFloat 4s ease-in-out infinite;
}

@keyframes emptyFloat {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}

/* Loading skeleton — holographic scan effect */
.kanban-board__skeleton-column {
  width: 300px;
  min-width: 300px;
  background: rgba(255, 255, 255, 0.5);
  border-radius: 12px;
  padding: 16px;
  animation: skeletonFadeIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
  position: relative;
  overflow: hidden;
}

.kanban-board__skeleton-column::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(
    180deg,
    transparent 0%,
    rgba(13, 148, 136, 0.04) 45%,
    rgba(13, 148, 136, 0.08) 50%,
    rgba(13, 148, 136, 0.04) 55%,
    transparent 100%
  );
  background-size: 100% 200%;
  animation: scanLine 2.5s ease-in-out infinite;
  pointer-events: none;
  border-radius: 12px;
}

@keyframes scanLine {
  0% { background-position: 0 -100%; }
  100% { background-position: 0 200%; }
}

@keyframes skeletonFadeIn {
  from { opacity: 0; transform: translateY(16px) scale(0.97); filter: blur(4px); }
  to { opacity: 1; transform: translateY(0) scale(1); filter: blur(0); }
}

.kanban-board__skeleton-header {
  height: 20px;
  width: 55%;
  background: linear-gradient(90deg, #e2e8f0 0%, #f1f5f9 40%, rgba(13, 148, 136, 0.08) 50%, #f1f5f9 60%, #e2e8f0 100%);
  background-size: 300% 100%;
  border-radius: 6px;
  margin-bottom: 14px;
  animation: shimmer 2.2s ease-in-out infinite;
}

.kanban-board__skeleton-card {
  height: 72px;
  background: linear-gradient(90deg, #ffffff 0%, #f8fafc 40%, rgba(13, 148, 136, 0.03) 50%, #f8fafc 60%, #ffffff 100%);
  background-size: 300% 100%;
  border-radius: 8px;
  margin-bottom: 8px;
  border: 1px solid rgba(15, 23, 42, 0.04);
  animation: shimmer 2.2s ease-in-out infinite;
}

@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}

/* Column drop indicator — pulsing glow */
.kanban-board__col-drop-indicator {
  display: none;
  position: fixed;
  width: 3px;
  background: #0d9488;
  border-radius: 2px;
  z-index: 9998;
  pointer-events: none;
  box-shadow: 0 0 8px rgba(13, 148, 136, 0.4), 0 0 20px rgba(13, 148, 136, 0.2);
  animation: dropIndicatorPulse 1s ease-in-out infinite;
}

@keyframes dropIndicatorPulse {
  0%, 100% { box-shadow: 0 0 8px rgba(13, 148, 136, 0.4), 0 0 20px rgba(13, 148, 136, 0.2); }
  50% { box-shadow: 0 0 16px rgba(13, 148, 136, 0.6), 0 0 40px rgba(13, 148, 136, 0.3); }
}

/* Add phase column */
.kanban-board__add-phase {
  min-width: 280px;
  flex-shrink: 0;
  display: flex;
  align-items: flex-start;
  padding-top: 2px;
}

.kanban-board__add-phase-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 14px 16px;
  background: rgba(255, 255, 255, 0.25);
  border: 2px dashed #cbd5e1;
  border-radius: 12px;
  color: #94a3b8;
  font-size: 1.3rem;
  font-weight: 550;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
  position: relative;
}

.kanban-board__add-phase-btn:hover {
  background: rgba(255, 255, 255, 0.5);
  border-color: #0d9488;
  color: #0d9488;
  transform: translateY(-2px);
  box-shadow: 0 0 0 4px rgba(13, 148, 136, 0.08), 0 8px 24px rgba(13, 148, 136, 0.1);
}

.kanban-board__add-phase-btn:hover svg {
  animation: addIconSpin 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes addIconSpin {
  0% { transform: rotate(0deg) scale(1); }
  50% { transform: rotate(90deg) scale(1.2); }
  100% { transform: rotate(90deg) scale(1); }
}

.kanban-board__add-phase-btn:active {
  transform: translateY(0) scale(0.98);
}

.kanban-board__add-phase-form {
  width: 100%;
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(8px);
  border: 2px solid #0d9488;
  border-radius: 12px;
  padding: 14px;
  animation: formExpand 0.35s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes formExpand {
  from {
    opacity: 0;
    transform: scale(0.95) translateY(6px);
    filter: blur(2px);
  }
  to {
    opacity: 1;
    transform: scale(1) translateY(0);
    filter: blur(0);
  }
}

.kanban-board__add-phase-input {
  width: 100%;
  padding: 8px 12px;
  border: 1.5px solid #e2e5ea;
  border-radius: 8px;
  font-size: 1.3rem;
  font-weight: 550;
  color: #0f172a;
  outline: none;
  margin-bottom: 10px;
  box-sizing: border-box;
}

.kanban-board__add-phase-input:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.15);
}

.kanban-board__add-phase-actions {
  display: flex;
  gap: 6px;
}

.kanban-board__add-phase-confirm {
  flex: 1;
  padding: 7px 14px;
  background: #0d9488;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}

.kanban-board__add-phase-confirm:hover {
  background: #0f766e;
}

.kanban-board__add-phase-confirm:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.kanban-board__add-phase-cancel {
  padding: 7px 14px;
  background: transparent;
  color: #64748b;
  border: 1.5px solid #e2e5ea;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s;
}

.kanban-board__add-phase-cancel:hover {
  background: #f1f5f9;
}
</style>
