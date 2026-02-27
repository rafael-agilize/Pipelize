<template>
  <div
    class="pipe-card"
    :class="{ 'pipe-card--dragging': isDraggingThis }"
    @mousedown.left="onMouseDown"
  >
    <!-- Hidden popover content — rendered but not visible, used by tippy -->
    <CardPreviewPopover ref="previewPopover" :card="card" class="pipe-card__popover-content" />

    <!-- SLA badge in top-right corner -->
    <div class="pipe-card__header">
      <span class="pipe-card__number">#{{ card.card_number }}</span>
      <SLABadge :status="card.sla_status" />
    </div>

    <!-- Card title -->
    <div class="pipe-card__title">
      {{ cardTitle }}
    </div>

    <!-- Card footer: assignee + comment count -->
    <div class="pipe-card__footer">
      <div
        v-if="assigneeName"
        class="pipe-card__assignee"
        :title="'Filter by: ' + assigneeName"
        @click.stop="$emit('filter-by-assignee', card.data.assignee)"
      >
        <span class="pipe-card__assignee-avatar">{{ assigneeInitials }}</span>
      </div>

      <div v-if="card.comment_count > 0" class="pipe-card__comments">
        <span class="pipe-card__comment-icon">&#x1F4AC;</span>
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
      // Try field-schema based title (first field value)
      const fields = this.$store.getters['pipe/kanban/getFields'] || []
      if (fields.length > 0 && this.card.data) {
        const firstField = fields[0]
        const val = this.card.data[String(firstField.id)]
        if (val) return String(val)
      }
      // Legacy fallback for old data format
      return (
        this.card.data?.title ||
        this.card.data?.name ||
        `Card #${this.card.card_number}`
      )
    },

    assigneeName() {
      const assignee = this.card.data?.assignee
      if (!assignee) return null
      // Could be a user ID (number) or a name string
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
    // Attach tippy.js popover for hover preview
    this._tippy = tippy(this.$el, {
      content: () => this.$refs.previewPopover?.$el,
      trigger: 'mouseenter',
      delay: [500, 0], // 500ms show delay, 0ms hide delay
      placement: 'right',
      interactive: true,
      appendTo: document.body,
      theme: 'card-preview',
      arrow: true,
      onShow: () => {
        // Pitfall 7: Suppress popover during drag operations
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
      // Prevent tooltip/hover preview interference during drag
      this.$emit('mousedown', event, this.card)
    },
  },
}
</script>

<style scoped>
.pipe-card {
  background: #ffffff;
  border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 12px;
  padding: 14px 16px;
  margin-bottom: 10px;
  cursor: grab;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04), 0 1px 2px rgba(0, 0, 0, 0.02);
  user-select: none;
  transition: box-shadow 0.18s ease, transform 0.18s ease, border-color 0.18s ease;
  position: relative;
}

.pipe-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08), 0 1px 3px rgba(0, 0, 0, 0.04);
  transform: translateY(-1px);
  border-color: rgba(99, 102, 241, 0.2);
}

.pipe-card:active {
  cursor: grabbing;
  transform: translateY(0);
}

.pipe-card--dragging {
  opacity: 0.25;
}

/* Hide popover content from normal card layout */
.pipe-card__popover-content {
  display: none;
}

.pipe-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.pipe-card__number {
  font-size: 1.15rem;
  color: #9ca3af;
  font-weight: 600;
  letter-spacing: 0.01em;
  font-variant-numeric: tabular-nums;
}

.pipe-card__title {
  font-size: 1.4rem;
  font-weight: 550;
  color: #1a1d21;
  line-height: 1.45;
  margin-bottom: 10px;
  word-break: break-word;
  letter-spacing: -0.01em;
}

.pipe-card__footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.pipe-card__assignee {
  cursor: pointer;
  flex-shrink: 0;
  transition: transform 0.15s;
}

.pipe-card__assignee:hover {
  transform: scale(1.08);
}

.pipe-card__assignee-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: linear-gradient(135deg, #e0e7ff, #ede9fe);
  color: #6366f1;
  font-size: 1.1rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.pipe-card__comments {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
}

.pipe-card__comment-icon {
  font-size: 1.25rem;
  line-height: 1;
  opacity: 0.7;
}

.pipe-card__comment-count {
  font-size: 1.15rem;
  color: #9ca3af;
  font-weight: 550;
}
</style>

<style>
/* Global tippy theme for card preview — must be non-scoped */
.tippy-box[data-theme~='card-preview'] {
  background-color: #ffffff;
  color: #1a1d21;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: 14px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12), 0 2px 8px rgba(0, 0, 0, 0.06);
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
