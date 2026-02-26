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
        <h3 class="phase-column__name">{{ phase.name }}</h3>
        <span class="phase-column__count">{{ stack.count }}</span>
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
  },

  emits: ['card-down', 'filter-by-assignee'],

  data() {
    return {
      isHovering: false,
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

    loadMore() {
      this.$store.dispatch('pipe/kanban/fetchMoreForPhase', {
        phaseId: this.phase.id,
      })
    },
  },
}
</script>

<style scoped>
.phase-column {
  width: 280px;
  min-width: 280px;
  background: var(--color-neutral-100, #f3f4f6);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  height: calc(100vh - 130px);
  border: 2px solid transparent;
  transition: border-color 0.15s, background 0.15s;
}

.phase-column--drop-valid {
  border-color: var(--color-success-400, #34d399);
  background: var(--color-success-50, #ecfdf5);
  box-shadow: 0 0 0 2px rgba(52, 211, 153, 0.2);
}

.phase-column--drop-source {
  opacity: 0.5;
}

.phase-column__header {
  padding: 12px 12px 8px;
  flex-shrink: 0;
}

.phase-column__header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.phase-column__name {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--color-neutral-800, #1f2937);
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.phase-column__count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  background: var(--color-neutral-300, #d1d5db);
  border-radius: 10px;
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--color-neutral-700, #374151);
  flex-shrink: 0;
}

.phase-column__sla-summary {
  margin-top: 4px;
  font-size: 0.7rem;
}

.phase-column__sla-late {
  color: var(--color-warning-600, #d97706);
  font-weight: 500;
}

.phase-column__sla-expired {
  color: var(--color-error-600, #dc2626);
  font-weight: 500;
}

.phase-column__sla-separator {
  color: var(--color-neutral-400, #9ca3af);
}

.phase-column__cards {
  flex: 1;
  overflow-y: auto;
  padding: 4px 8px 8px;
  min-height: 60px;
  position: relative;
}

.phase-column__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 12px;
  border: 2px dashed var(--color-neutral-300, #d1d5db);
  border-radius: 6px;
  margin-top: 4px;
}

.phase-column__empty-text {
  font-size: 0.8rem;
  color: var(--color-neutral-400, #9ca3af);
  text-align: center;
}
</style>
