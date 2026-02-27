<template>
  <div
    class="phase-column"
    :class="{
      'phase-column--drop-valid': isValidDropTarget,
      'phase-column--drop-source': isSourceColumn,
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
        >⠿</span>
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
            +
          </button>
        </div>
      </div>
      <div v-if="hasSLASummary" class="phase-column__sla-summary">
        <span v-if="stack.late_count > 0" class="phase-column__sla-late">
          {{ $t('kanban.lateSummary', { count: stack.late_count }) }}
        </span>
        <span
          v-if="stack.late_count > 0 && stack.expired_count > 0"
          class="phase-column__sla-separator"
        >,
        </span>
        <span v-if="stack.expired_count > 0" class="phase-column__sla-expired">
          {{ $t('kanban.expiredSummary', { count: stack.expired_count }) }}
        </span>
      </div>
    </div>

    <!-- Card list with infinite scroll — wrapping div avoids $attrs v-on issue -->
    <div class="phase-column__cards">
    <InfiniteScroll
      :current-count="stack.results.length"
      :max-count="stack.count"
      :loading="stack.loading || false"
      @load-next-page="loadMore"
    >
      <!-- Empty state -->
      <div v-if="stack.count === 0" class="phase-column__empty">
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
      // { count, late_count, expired_count, results: [], loading: false }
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
  width: 320px;
  min-width: 320px;
  background: rgba(255, 255, 255, 0.45);
  border-radius: 14px;
  display: flex;
  flex-direction: column;
  height: calc(100vh - 140px);
  border: 2px solid transparent;
  transition: border-color 0.2s, background 0.2s, box-shadow 0.2s;
}

.phase-column--drop-valid {
  border-color: #10b981;
  background: rgba(16, 185, 129, 0.06);
  box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.12);
}

.phase-column--drop-source {
  opacity: 0.45;
}

.phase-column__header {
  padding: 18px 16px 12px;
  flex-shrink: 0;
}

.phase-column__header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.phase-column__header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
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
  border-radius: 8px;
  background: transparent;
  color: #9ca3af;
  font-size: 1.6rem;
  font-weight: 500;
  line-height: 1;
  cursor: pointer;
  transition: background 0.15s, color 0.15s, transform 0.15s;
}

.phase-column__add-btn:hover {
  background: #ede9fe;
  color: #7c3aed;
  transform: scale(1.05);
}

.phase-column__add-btn:active {
  transform: scale(0.95);
}

.phase-column__add-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
  transform: none;
}

.phase-column__drag-handle {
  cursor: grab;
  color: #d1d5db;
  font-size: 1.3rem;
  line-height: 1;
  padding: 2px;
  border-radius: 4px;
  user-select: none;
  flex-shrink: 0;
  transition: color 0.15s;
}

.phase-column__drag-handle:hover {
  color: #7c3aed;
}

.phase-column__drag-handle:active {
  cursor: grabbing;
}

.phase-column__name {
  font-size: 1.4rem;
  font-weight: 650;
  color: #1a1d21;
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  letter-spacing: -0.02em;
  cursor: default;
}

.phase-column__rename-input {
  font-size: 1.4rem;
  font-weight: 650;
  color: #1a1d21;
  letter-spacing: -0.02em;
  border: 1px solid #7c3aed;
  border-radius: 6px;
  padding: 2px 8px;
  outline: none;
  background: #fff;
  min-width: 0;
  flex: 1;
  box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.15);
}

.phase-column__count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 22px;
  height: 22px;
  padding: 0 7px;
  background: rgba(0, 0, 0, 0.06);
  border-radius: 7px;
  font-size: 1.15rem;
  font-weight: 700;
  color: #6b7280;
  flex-shrink: 0;
}

.phase-column__sla-summary {
  margin-top: 6px;
  font-size: 1.15rem;
  font-weight: 500;
}

.phase-column__sla-late {
  color: #d97706;
  font-weight: 600;
}

.phase-column__sla-expired {
  color: #dc2626;
  font-weight: 600;
}

.phase-column__sla-separator {
  color: #d1d5db;
}

.phase-column__cards {
  flex: 1;
  overflow-y: auto;
  padding: 4px 12px 12px;
  min-height: 60px;
  position: relative;
}

/* Custom scrollbar for card list */
.phase-column__cards::-webkit-scrollbar {
  width: 5px;
}

.phase-column__cards::-webkit-scrollbar-track {
  background: transparent;
}

.phase-column__cards::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.1);
  border-radius: 3px;
}

.phase-column__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32px 16px;
  border: 2px dashed rgba(0, 0, 0, 0.08);
  border-radius: 12px;
  margin-top: 4px;
}

.phase-column__empty-text {
  font-size: 1.3rem;
  color: #b0b5be;
  text-align: center;
  font-weight: 450;
}
</style>
