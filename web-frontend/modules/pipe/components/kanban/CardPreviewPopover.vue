<template>
  <div class="card-preview-popover">
    <!-- Card title -->
    <div class="card-preview-popover__title">
      {{ cardTitle }}
    </div>

    <!-- Key field values (up to 5 non-empty fields) -->
    <div v-if="previewFields.length > 0" class="card-preview-popover__fields">
      <div
        v-for="field in previewFields"
        :key="field.key"
        class="card-preview-popover__field"
      >
        <span class="card-preview-popover__field-label">{{ field.label }}</span>
        <span class="card-preview-popover__field-value">{{ field.value }}</span>
      </div>
    </div>

    <!-- Assignee -->
    <div v-if="assigneeName" class="card-preview-popover__assignee">
      <span class="card-preview-popover__assignee-avatar">{{ assigneeInitials }}</span>
      <span class="card-preview-popover__assignee-name">{{ assigneeName }}</span>
    </div>

    <!-- SLA status -->
    <div v-if="card.sla_status" class="card-preview-popover__sla">
      <SLABadge :status="card.sla_status" />
      <span class="card-preview-popover__sla-label">{{ slaLabel }}</span>
    </div>

    <!-- Comment count -->
    <div v-if="card.comment_count > 0" class="card-preview-popover__comments">
      <span class="card-preview-popover__comment-icon">&#x1F4AC;</span>
      <span class="card-preview-popover__comment-count">
        {{ card.comment_count }}
        {{ card.comment_count === 1 ? 'comment' : 'comments' }}
      </span>
    </div>
  </div>
</template>

<script>
import SLABadge from '@baserow/modules/pipe/components/kanban/SLABadge'

export default {
  name: 'CardPreviewPopover',
  components: { SLABadge },

  props: {
    card: {
      type: Object,
      required: true,
    },
  },

  computed: {
    cardTitle() {
      return (
        this.card.data?.title ||
        this.card.data?.name ||
        `Card #${this.card.card_number}`
      )
    },

    previewFields() {
      if (!this.card.data) return []

      const EXCLUDED_KEYS = ['title', 'name', 'assignee']
      const entries = Object.entries(this.card.data)
        .filter(([key, value]) => {
          if (EXCLUDED_KEYS.includes(key)) return false
          if (value === null || value === undefined || value === '') return false
          return true
        })
        .slice(0, 5)

      return entries.map(([key, value]) => ({
        key,
        label: this.formatFieldLabel(key),
        value: this.formatFieldValue(value),
      }))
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

    slaLabel() {
      const labels = {
        on_time: 'On time',
        on_track: 'On track',
        late: 'Late',
        expired: 'Expired',
      }
      return labels[this.card.sla_status] || this.card.sla_status
    },
  },

  methods: {
    formatFieldLabel(key) {
      // Strip field_ prefix and convert underscores to spaces
      return key
        .replace(/^field_/, '')
        .replace(/_/g, ' ')
        .replace(/\b\w/g, (c) => c.toUpperCase())
    },

    formatFieldValue(value) {
      if (typeof value === 'boolean') return value ? 'Yes' : 'No'
      if (Array.isArray(value)) return value.join(', ')
      if (typeof value === 'object' && value !== null) return JSON.stringify(value)
      return String(value)
    },
  },
}
</script>

<style scoped>
.card-preview-popover {
  max-width: 280px;
  background: #ffffff;
  padding: 10px 12px;
  font-size: 0.8rem;
  line-height: 1.4;
  color: var(--color-neutral-800, #1f2937);
}

.card-preview-popover__title {
  font-weight: 600;
  font-size: 0.875rem;
  color: var(--color-neutral-900, #111827);
  margin-bottom: 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-preview-popover__fields {
  margin-bottom: 8px;
  border-top: 1px solid var(--color-neutral-100, #f3f4f6);
  padding-top: 6px;
}

.card-preview-popover__field {
  display: flex;
  gap: 6px;
  margin-bottom: 3px;
  overflow: hidden;
}

.card-preview-popover__field-label {
  color: var(--color-neutral-400, #9ca3af);
  flex-shrink: 0;
  min-width: 60px;
  max-width: 90px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-preview-popover__field-value {
  color: var(--color-neutral-700, #374151);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.card-preview-popover__assignee {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
  border-top: 1px solid var(--color-neutral-100, #f3f4f6);
  padding-top: 6px;
}

.card-preview-popover__assignee-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--color-primary-100, #e0e7ff);
  color: var(--color-primary-700, #4338ca);
  font-size: 0.6rem;
  font-weight: 700;
  flex-shrink: 0;
}

.card-preview-popover__assignee-name {
  color: var(--color-neutral-700, #374151);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-preview-popover__sla {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.card-preview-popover__sla-label {
  color: var(--color-neutral-600, #4b5563);
}

.card-preview-popover__comments {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--color-neutral-500, #6b7280);
}

.card-preview-popover__comment-icon {
  font-size: 0.75rem;
}

.card-preview-popover__comment-count {
  font-size: 0.75rem;
}
</style>
