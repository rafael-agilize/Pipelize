<template>
  <div
    class="phase-column"
    :class="{
      'phase-column--drop-valid': isValidDropTarget,
      'phase-column--drop-source': isSourceColumn,
      'phase-column--has-rules-drop': isDropZoneWithRules,
    }"
    :data-phase-id="phase.id"
    @mouseenter="onMouseEnter"
    @mouseleave="onMouseLeave"
  >
    <!-- Column header -->
    <div class="phase-column__header">
      <div class="phase-column__header-row">
        <span
          class="phase-column__drag-handle"
          :title="$t('kanban.reorderPhase')"
          @mousedown="onDragHandleDown"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
            <circle cx="9" cy="5" r="1.5"/><circle cx="15" cy="5" r="1.5"/>
            <circle cx="9" cy="12" r="1.5"/><circle cx="15" cy="12" r="1.5"/>
            <circle cx="9" cy="19" r="1.5"/><circle cx="15" cy="19" r="1.5"/>
          </svg>
        </span>
        <h3
          v-if="!isRenaming"
          class="phase-column__name"
          @dblclick="startRename"
        >{{ phase.name }}</h3>
        <input
          v-else
          ref="renameInput"
          v-model="renameName"
          class="phase-column__rename-input"
          @keydown.enter="confirmRename"
          @keydown.escape="cancelRename"
          @blur="confirmRename"
        />
        <div class="phase-column__header-actions">
          <span class="phase-column__count">{{ stack.count }}</span>
          <button
            v-if="canCreateCard"
            class="phase-column__add-btn"
            :disabled="creatingCard"
            :title="$t('kanban.addCard')"
            @click="addCard"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
              <path d="M12 5v14M5 12h14"/>
            </svg>
          </button>
        </div>
      </div>
      <div v-if="hasSLASummary" class="phase-column__sla-summary">
        <span v-if="stack.late_count > 0" class="phase-column__sla-late">
          {{ stack.late_count }} late
        </span>
        <span
          v-if="stack.late_count > 0 && stack.expired_count > 0"
          class="phase-column__sla-separator"
        >
          &middot;
        </span>
        <span v-if="stack.expired_count > 0" class="phase-column__sla-expired">
          {{ stack.expired_count }} expired
        </span>
      </div>
    </div>

    <!-- Card list with infinite scroll -->
    <div class="phase-column__cards">
    <InfiniteScroll
      :current-count="stack.results.length"
      :max-count="stack.count"
      :loading="stack.loading || false"
      @load-next-page="loadMore"
    >
      <!-- Empty state -->
      <div v-if="stack.count === 0" class="phase-column__empty">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" style="opacity: 0.35; margin-bottom: 6px;">
          <rect x="3" y="3" width="18" height="18" rx="2"/>
          <path d="M12 8v8M8 12h8"/>
        </svg>
        <span class="phase-column__empty-text">{{
          $t('kanban.emptyPhase')
        }}</span>
      </div>

      <PipeCardItem
        v-for="card in stack.results"
        :key="card.id"
        :card="card"
        :phase-id="phase.id"
        @mousedown="cardDown"
        @filter-by-assignee="$emit('filter-by-assignee', $event)"
      />
    </InfiniteScroll>
    </div>
  </div>
</template>

<script>
import PipeCardItem from '@baserow/modules/pipe/components/kanban/PipeCardItem'
import InfiniteScroll from '@baserow/modules/core/components/helpers/InfiniteScroll'

export default {
  name: 'PhaseColumn',
  components: { PipeCardItem, InfiniteScroll },

  props: {
    phase: {
      type: Object,
      required: true,
    },
    stack: {
      type: Object,
      required: true,
    },
    canCreateCard: {
      type: Boolean,
      default: false,
    },
  },

  emits: ['card-down', 'filter-by-assignee', 'card-created', 'column-drag-start', 'phase-renamed'],

  data() {
    return {
      isHovering: false,
      creatingCard: false,
      isRenaming: false,
      renameName: '',
    }
  },

  computed: {
    draggingCard() {
      return this.$store.getters['pipe/kanban/getDraggingCard']
    },

    isDragging() {
      return this.draggingCard !== null
    },

    isSourceColumn() {
      if (!this.isDragging) return false
      return (
        this.$store.state['pipe/kanban']?.draggingSourcePhaseId === this.phase.id
      )
    },

    isValidDropTarget() {
      return this.isDragging && this.isHovering && !this.isSourceColumn
    },

    hasSLASummary() {
      return (this.stack.late_count || 0) > 0 || (this.stack.expired_count || 0) > 0
    },

    hasRules() {
      return this.phase.has_rules === true
    },

    isDropZoneWithRules() {
      return this.isDragging && this.hasRules && !this.isSourceColumn
    },
  },

  methods: {
    onMouseEnter() {
      this.isHovering = true
    },

    onMouseLeave() {
      this.isHovering = false
    },

    cardDown(event, card) {
      this.$emit('card-down', event, card, this.phase.id)
    },

    async addCard() {
      if (this.creatingCard) return
      this.creatingCard = true
      try {
        const card = await this.$store.dispatch('pipe/kanban/createCard', {
          phaseId: this.phase.id,
        })
        this.$emit('card-created', card)
      } finally {
        this.creatingCard = false
      }
    },

    loadMore() {
      this.$store.dispatch('pipe/kanban/fetchMoreForPhase', {
        phaseId: this.phase.id,
      })
    },

    onDragHandleDown(event) {
      this.$emit('column-drag-start', event, this.phase)
    },

    startRename() {
      this.isRenaming = true
      this.renameName = this.phase.name
      this.$nextTick(() => {
        this.$refs.renameInput?.focus()
        this.$refs.renameInput?.select()
      })
    },

    confirmRename() {
      if (!this.isRenaming) return
      const newName = this.renameName.trim()
      this.isRenaming = false
      if (newName && newName !== this.phase.name) {
        this.$emit('phase-renamed', { phaseId: this.phase.id, name: newName })
      }
    },

    cancelRename() {
      this.isRenaming = false
      this.renameName = ''
    },
  },
}
</script>

<style scoped>
.phase-column {
  width: 300px;
  min-width: 300px;
  background: rgba(255, 255, 255, 0.55);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  height: calc(100vh - 130px);
  border: 1.5px solid rgba(255, 255, 255, 0.7);
  transition: border-color 0.25s, background 0.25s, box-shadow 0.25s;
}

.phase-column--drop-valid {
  border-color: #0d9488;
  background: rgba(13, 148, 136, 0.05);
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
}

.phase-column--drop-source {
  opacity: 0.4;
}

.phase-column--has-rules-drop {
  border-color: #f59e0b;
  box-shadow: inset 0 0 0 2px rgba(245, 158, 11, 0.25);
  transition: border-color 0.2s, box-shadow 0.2s;
}

.phase-column__header {
  padding: 14px 14px 10px;
  flex-shrink: 0;
}

.phase-column__header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.phase-column__header-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.phase-column__add-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  transition: background 0.15s, color 0.15s, transform 0.1s;
}

.phase-column__add-btn:hover {
  background: #f0fdfa;
  color: #0d9488;
  transform: scale(1.08);
}

.phase-column__add-btn:active {
  transform: scale(0.92);
}

.phase-column__add-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
  transform: none;
}

.phase-column__drag-handle {
  cursor: grab;
  color: #cbd5e1;
  line-height: 1;
  padding: 3px;
  border-radius: 4px;
  user-select: none;
  flex-shrink: 0;
  transition: color 0.15s;
  display: flex;
  align-items: center;
}

.phase-column__drag-handle:hover {
  color: #0d9488;
}

.phase-column__drag-handle:active {
  cursor: grabbing;
}

.phase-column__name {
  font-size: 1.3rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  letter-spacing: -0.025em;
  cursor: default;
  flex: 1;
}

.phase-column__rename-input {
  font-size: 1.3rem;
  font-weight: 650;
  color: #0f172a;
  letter-spacing: -0.025em;
  border: 1.5px solid #0d9488;
  border-radius: 6px;
  padding: 2px 8px;
  outline: none;
  background: #fff;
  min-width: 0;
  flex: 1;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.15);
}

.phase-column__count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 22px;
  height: 22px;
  padding: 0 7px;
  background: #f1f5f9;
  border-radius: 6px;
  font-size: 1.1rem;
  font-weight: 700;
  color: #64748b;
  flex-shrink: 0;
}

.phase-column__sla-summary {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  font-size: 1.1rem;
  font-weight: 550;
}

.phase-column__sla-late {
  color: #ea580c;
}

.phase-column__sla-expired {
  color: #dc2626;
}

.phase-column__sla-separator {
  color: #cbd5e1;
}

.phase-column__cards {
  flex: 1;
  overflow-y: auto;
  padding: 2px 10px 10px;
  min-height: 60px;
  position: relative;
}

.phase-column__cards::-webkit-scrollbar {
  width: 4px;
}

.phase-column__cards::-webkit-scrollbar-track {
  background: transparent;
}

.phase-column__cards::-webkit-scrollbar-thumb {
  background: rgba(15, 23, 42, 0.08);
  border-radius: 2px;
}

.phase-column__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 28px 16px;
  border: 1.5px dashed #e2e8f0;
  border-radius: 10px;
  margin-top: 2px;
}

.phase-column__empty-text {
  font-size: 1.2rem;
  color: #94a3b8;
  text-align: center;
  font-weight: 450;
}
</style>
