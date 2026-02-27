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
  max-width: 300px;
  background: #ffffff;
  padding: 14px 16px;
  font-size: 1.3rem;
  line-height: 1.45;
  color: #1a1d21;
}

.card-preview-popover__title {
  font-weight: 650;
  font-size: 1.4rem;
  color: #1a1d21;
  margin-bottom: 10px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  letter-spacing: -0.01em;
}

.card-preview-popover__fields {
  margin-bottom: 10px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  padding-top: 8px;
}

.card-preview-popover__field {
  display: flex;
  gap: 8px;
  margin-bottom: 4px;
  overflow: hidden;
}

.card-preview-popover__field-label {
  color: #9ca3af;
  flex-shrink: 0;
  min-width: 65px;
  max-width: 95px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}

.card-preview-popover__field-value {
  color: #374151;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  font-weight: 450;
}

.card-preview-popover__assignee {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  padding-top: 8px;
}

.card-preview-popover__assignee-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: linear-gradient(135deg, #e0e7ff, #ede9fe);
  color: #6366f1;
  font-size: 1.25rem;
  font-weight: 700;
  flex-shrink: 0;
}

.card-preview-popover__assignee-name {
  color: #374151;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}

.card-preview-popover__sla {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 8px;
}

.card-preview-popover__sla-label {
  color: #4b5563;
  font-weight: 500;
}

.card-preview-popover__comments {
  display: flex;
  align-items: center;
  gap: 5px;
  color: #9ca3af;
}

.card-preview-popover__comment-icon {
  font-size: 1.25rem;
}

.card-preview-popover__comment-count {
  font-size: 1.25rem;
  font-weight: 500;
}
</style>
