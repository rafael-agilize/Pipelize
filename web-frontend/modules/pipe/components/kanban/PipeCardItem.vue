<template>
  <div
    class="pipe-card"
    :class="{
      'pipe-card--dragging': isDraggingThis,
      [`pipe-card--sla-${card.sla_status}`]: card.sla_status,
    }"
    @mousedown.left="onMouseDown"
  >
    <!-- Hidden popover content — rendered but not visible, used by tippy -->
    <CardPreviewPopover ref="previewPopover" :card="card" class="pipe-card__popover-content" />

    <!-- Card header -->
    <div class="pipe-card__header">
      <span class="pipe-card__number">#{{ card.card_number }}</span>
      <SLABadge :status="card.sla_status" />
    </div>

    <!-- Card title -->
    <div class="pipe-card__title">
      {{ cardTitle }}
    </div>

    <!-- Card footer: assignee + comment count -->
    <div v-if="assigneeName || card.comment_count > 0" class="pipe-card__footer">
      <div
        v-if="assigneeName"
        class="pipe-card__assignee"
        :title="'Filter by: ' + assigneeName"
        @click.stop="$emit('filter-by-assignee', card.data.assignee)"
      >
        <span class="pipe-card__assignee-avatar">{{ assigneeInitials }}</span>
        <span class="pipe-card__assignee-name">{{ assigneeName }}</span>
      </div>

      <div v-if="card.comment_count > 0" class="pipe-card__comments">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="m3 21 1.9-5.7a8.5 8.5 0 1 1 3.8 3.8z"/>
        </svg>
        <span class="pipe-card__comment-count">{{ card.comment_count }}</span>
      </div>
    </div>
  </div>
</template>

<script>
import tippy from 'tippy.js'
import 'tippy.js/dist/tippy.css'
import SLABadge from '@baserow/modules/pipe/components/kanban/SLABadge'
import CardPreviewPopover from '@baserow/modules/pipe/components/kanban/CardPreviewPopover'

export default {
  name: 'PipeCardItem',
  components: { SLABadge, CardPreviewPopover },

  props: {
    card: {
      type: Object,
      required: true,
    },
    phaseId: {
      type: Number,
      required: true,
    },
  },

  emits: ['mousedown', 'filter-by-assignee', 'open-card'],

  computed: {
    cardTitle() {
      const fields = this.$store.getters['pipe/kanban/getFields'] || []
      if (fields.length > 0 && this.card.data) {
        const firstField = fields[0]
        const val = this.card.data[String(firstField.id)]
        if (val) return String(val)
      }
      return (
        this.card.data?.title ||
        this.card.data?.name ||
        `Card #${this.card.card_number}`
      )
    },

    assigneeName() {
      const assignee = this.card.data?.assignee
      if (!assignee) return null
      if (typeof assignee === 'string' && assignee.trim()) return assignee
      if (typeof assignee === 'number') return `User ${assignee}`
      return null
    },

    assigneeInitials() {
      if (!this.assigneeName) return ''
      const parts = this.assigneeName.split(' ').filter(Boolean)
      if (parts.length === 1) return parts[0].charAt(0).toUpperCase()
      return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase()
    },

    isDraggingThis() {
      const dragging = this.$store.getters['pipe/kanban/getDraggingCard']
      return dragging && dragging.id === this.card.id
    },
  },

  mounted() {
    this._tippy = tippy(this.$el, {
      content: () => this.$refs.previewPopover?.$el,
      trigger: 'mouseenter',
      delay: [500, 0],
      placement: 'right',
      interactive: true,
      appendTo: document.body,
      theme: 'card-preview',
      arrow: true,
      onShow: () => {
        if (this.$store.getters['pipe/kanban/getDraggingCard'] !== null) {
          return false
        }
      },
    })
  },

  beforeUnmount() {
    this._tippy?.destroy()
  },

  methods: {
    onMouseDown(event) {
      this.$emit('mousedown', event, this.card)
    },
  },
}
</script>

<style scoped>
.pipe-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-left: 3px solid #e2e8f0;
  border-radius: 10px;
  padding: 12px 14px;
  margin-bottom: 8px;
  cursor: grab;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  user-select: none;
  transition: box-shadow 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
  position: relative;
}

.pipe-card:hover {
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08), 0 1px 4px rgba(15, 23, 42, 0.04);
  transform: translateY(-2px);
  border-color: #cbd5e1;
}

.pipe-card:active {
  cursor: grabbing;
  transform: translateY(0);
}

.pipe-card--dragging {
  opacity: 0.2;
}

/* SLA left border accents */
.pipe-card--sla-on_time,
.pipe-card--sla-on_track {
  border-left-color: #10b981;
}

.pipe-card--sla-approaching {
  border-left-color: #f59e0b;
}

.pipe-card--sla-late {
  border-left-color: #f97316;
}

.pipe-card--sla-expired {
  border-left-color: #ef4444;
}

/* Hide popover content from normal card layout */
.pipe-card__popover-content {
  display: none;
}

.pipe-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.pipe-card__number {
  font-size: 1.1rem;
  color: #94a3b8;
  font-weight: 600;
  letter-spacing: 0.02em;
  font-variant-numeric: tabular-nums;
}

.pipe-card__title {
  font-size: 1.35rem;
  font-weight: 550;
  color: #0f172a;
  line-height: 1.4;
  margin-bottom: 8px;
  word-break: break-word;
  letter-spacing: -0.015em;
}

.pipe-card__footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid #f1f5f9;
}

.pipe-card__assignee {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  flex-shrink: 0;
  transition: opacity 0.15s;
}

.pipe-card__assignee:hover {
  opacity: 0.75;
}

.pipe-card__assignee-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 6px;
  background: #f0fdfa;
  color: #0d9488;
  font-size: 1rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.pipe-card__assignee-name {
  font-size: 1.1rem;
  color: #64748b;
  font-weight: 500;
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pipe-card__comments {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  color: #94a3b8;
}

.pipe-card__comment-count {
  font-size: 1.1rem;
  color: #94a3b8;
  font-weight: 550;
}
</style>

<style>
/* Global tippy theme for card preview — must be non-scoped */
.tippy-box[data-theme~='card-preview'] {
  background-color: #ffffff;
  color: #0f172a;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(15, 23, 42, 0.12), 0 2px 8px rgba(15, 23, 42, 0.06);
  padding: 0;
}

.tippy-box[data-theme~='card-preview'] .tippy-content {
  padding: 0;
}

.tippy-box[data-theme~='card-preview'] .tippy-arrow {
  color: #ffffff;
}

/* Override scoped display:none when tippy moves popover to body */
.tippy-box[data-theme~='card-preview'] .pipe-card__popover-content {
  display: block;
}
</style>
