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
  border: 1px solid var(--color-neutral-200, #e5e7eb);
  border-radius: 6px;
  padding: 10px 12px;
  margin-bottom: 8px;
  cursor: grab;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  user-select: none;
  transition: box-shadow 0.1s, opacity 0.1s;
  position: relative;
}

.pipe-card:hover {
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.1);
  border-color: var(--color-primary-300, #a5b4fc);
}

.pipe-card--dragging {
  opacity: 0.3;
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
  font-size: 0.7rem;
  color: var(--color-neutral-400, #9ca3af);
  font-weight: 500;
}

.pipe-card__title {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--color-neutral-900, #111827);
  line-height: 1.4;
  margin-bottom: 8px;
  word-break: break-word;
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
}

.pipe-card__assignee-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--color-primary-100, #e0e7ff);
  color: var(--color-primary-700, #4338ca);
  font-size: 0.65rem;
  font-weight: 700;
}

.pipe-card__assignee:hover .pipe-card__assignee-avatar {
  background: var(--color-primary-200, #c7d2fe);
}

.pipe-card__comments {
  display: flex;
  align-items: center;
  gap: 3px;
  margin-left: auto;
}

.pipe-card__comment-icon {
  font-size: 0.75rem;
  line-height: 1;
}

.pipe-card__comment-count {
  font-size: 0.7rem;
  color: var(--color-neutral-500, #6b7280);
}
</style>

<style>
/* Global tippy theme for card preview — must be non-scoped */
.tippy-box[data-theme~='card-preview'] {
  background-color: #ffffff;
  color: var(--color-neutral-800, #1f2937);
  border: 1px solid var(--color-neutral-200, #e5e7eb);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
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
