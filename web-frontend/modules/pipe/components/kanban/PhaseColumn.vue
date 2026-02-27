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
    <div class="phase-column__header" :class="{ 'phase-column__header--highlighted': isHighlighted }">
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
          <div class="phase-column__kebab-wrapper">
            <button
              class="phase-column__kebab-btn"
              @click.stop="toggleMenu"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <circle cx="12" cy="5" r="2"/>
                <circle cx="12" cy="12" r="2"/>
                <circle cx="12" cy="19" r="2"/>
              </svg>
            </button>
            <div v-if="showMenu" v-click-outside="closeMenu" class="phase-column__menu">
              <button class="phase-column__menu-item" @click="onManageRules">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>
                </svg>
                {{ $t('phaseMenu.manageRules') }}
              </button>
              <button class="phase-column__menu-item phase-column__menu-item--danger" @click="onDeletePhase">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M3 6h18M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>
                </svg>
                {{ $t('phaseMenu.deletePhase') }}
              </button>
            </div>
          </div>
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
import KanbanService from '@baserow/modules/pipe/services/kanban'

export default {
  name: 'PhaseColumn',
  components: { PipeCardItem, InfiniteScroll },

  directives: {
    'click-outside': {
      mounted(el, binding) {
        el._clickOutside = (e) => {
          if (!el.contains(e.target)) binding.value()
        }
        setTimeout(() => document.addEventListener('click', el._clickOutside), 0)
      },
      unmounted(el) {
        document.removeEventListener('click', el._clickOutside)
      },
    },
  },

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

  emits: ['card-down', 'filter-by-assignee', 'card-created', 'column-drag-start', 'phase-renamed', 'manage-rules'],

  data() {
    return {
      isHovering: false,
      creatingCard: false,
      isRenaming: false,
      renameName: '',
      showMenu: false,
      deleting: false,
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

    isHighlighted() {
      return !!this.$store.state['pipe/kanban'].highlightedPhaseIds?.[this.phase.id]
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

    toggleMenu() {
      this.showMenu = !this.showMenu
    },

    closeMenu() {
      this.showMenu = false
    },

    onManageRules() {
      this.$emit('manage-rules', this.phase)
      this.showMenu = false
    },

    async onDeletePhase() {
      this.showMenu = false
      if (!window.confirm(this.$t('phaseMenu.deleteConfirm'))) return
      if (this.deleting) return
      this.deleting = true
      try {
        await KanbanService(this.$client).deletePhase({ phaseId: this.phase.id })
        this.$store.commit('pipe/kanban/REMOVE_PHASE', this.phase.id)
      } catch (e) {
        this.$store.dispatch('toast/error', {
          title: 'Delete failed',
          message: e?.response?.data?.detail || 'Could not delete phase',
        })
      } finally {
        this.deleting = false
      }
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
  transition: border-color 0.3s, background 0.3s, box-shadow 0.3s, transform 0.3s, opacity 0.3s, filter 0.3s;
  will-change: transform;
}

.phase-column--drop-valid {
  border-color: #0d9488;
  background: rgba(13, 148, 136, 0.05);
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1), 0 0 30px rgba(13, 148, 136, 0.08);
  animation: dropTargetPulse 1.2s ease-in-out infinite;
}

@keyframes dropTargetPulse {
  0%, 100% {
    box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1), 0 0 30px rgba(13, 148, 136, 0.08);
  }
  50% {
    box-shadow: 0 0 0 6px rgba(13, 148, 136, 0.15), 0 0 50px rgba(13, 148, 136, 0.12);
  }
}

.phase-column--drop-source {
  opacity: 0.3;
  transform: scale(0.98);
  filter: grayscale(0.3);
}

.phase-column--has-rules-drop {
  border-color: #f59e0b;
  box-shadow: inset 0 0 0 2px rgba(245, 158, 11, 0.25);
  transition: border-color 0.2s, box-shadow 0.2s;
}

.phase-column__header {
  padding: 14px 14px 10px;
  flex-shrink: 0;
  border-radius: 12px 12px 0 0;
}

.phase-column__header--highlighted {
  animation: headerFlash 1.2s ease-out;
}

@keyframes headerFlash {
  0%   { background: rgba(13, 148, 136, 0.15); }
  60%  { background: rgba(13, 148, 136, 0.08); }
  100% { background: transparent; }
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
  transition: background 0.2s, color 0.2s, transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.2s;
}

.phase-column__add-btn:hover {
  background: #f0fdfa;
  color: #0d9488;
  transform: scale(1.15);
  box-shadow: 0 0 12px rgba(13, 148, 136, 0.15);
}

.phase-column__add-btn:hover svg {
  animation: addBtnPop 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes addBtnPop {
  0% { transform: rotate(0deg); }
  50% { transform: rotate(90deg) scale(1.1); }
  100% { transform: rotate(90deg); }
}

.phase-column__add-btn:active {
  transform: scale(0.88);
  transition-duration: 0.08s;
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
  transition: color 0.2s, transform 0.2s;
  display: flex;
  align-items: center;
}

.phase-column__drag-handle:hover {
  color: #0d9488;
  transform: scale(1.1);
}

.phase-column__drag-handle:hover svg circle {
  animation: gripDotWiggle 0.5s ease-in-out;
}

@keyframes gripDotWiggle {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-0.5px); }
  75% { transform: translateX(0.5px); }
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
  transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1), background 0.2s;
}

.phase-column__count:not(:empty) {
  animation: countPop 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes countPop {
  0% { transform: scale(1); }
  40% { transform: scale(1.2); }
  100% { transform: scale(1); }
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
  animation: slaCountGlow 2s ease-in-out infinite;
}

.phase-column__sla-expired {
  color: #dc2626;
  animation: slaCountGlow 1.5s ease-in-out infinite;
}

@keyframes slaCountGlow {
  0%, 100% { text-shadow: none; opacity: 1; }
  50% { text-shadow: 0 0 8px currentColor; opacity: 0.8; }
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
  animation: emptyBorderDash 8s linear infinite, emptyFadeIn 0.5s ease both;
  background-image: radial-gradient(circle at 50% 50%, rgba(13, 148, 136, 0.02), transparent 70%);
}

@keyframes emptyBorderDash {
  to { border-color: rgba(13, 148, 136, 0.2); }
}

@keyframes emptyFadeIn {
  from { opacity: 0; transform: scale(0.96); }
  to { opacity: 1; transform: scale(1); }
}

.phase-column__empty svg {
  animation: emptyIconFloat 3s ease-in-out infinite;
}

@keyframes emptyIconFloat {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  50% { transform: translateY(-4px) rotate(3deg); }
}

.phase-column__empty-text {
  font-size: 1.2rem;
  color: #94a3b8;
  text-align: center;
  font-weight: 450;
}

.phase-column__kebab-wrapper {
  position: relative;
}

.phase-column__kebab-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  transition: all 0.15s;
}

.phase-column__kebab-btn:hover {
  background: rgba(15, 23, 42, 0.06);
  color: #475569;
}

.phase-column__menu {
  position: absolute;
  top: 100%;
  right: 0;
  z-index: 50;
  min-width: 180px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12), 0 2px 6px rgba(15, 23, 42, 0.06);
  padding: 4px;
  animation: menuSlideIn 0.2s ease;
}

@keyframes menuSlideIn {
  from { opacity: 0; transform: translateY(-4px) scale(0.96); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

.phase-column__menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 8px 12px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #334155;
  font-size: 1.2rem;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s;
  text-align: left;
}

.phase-column__menu-item:hover {
  background: #f1f5f9;
}

.phase-column__menu-item--danger {
  color: #dc2626;
}

.phase-column__menu-item--danger:hover {
  background: #fef2f2;
}
</style>
