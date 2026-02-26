<template>
  <div
    class="card-detail-panel"
    :class="{ 'card-detail-panel--open': isOpen }"
    @keydown.esc="$emit('close')"
    tabindex="-1"
  >
    <!-- Backdrop overlay (click outside to close) -->
    <div class="card-detail-panel__backdrop" @click="$emit('close')"></div>

    <!-- Panel content -->
    <div class="card-detail-panel__content">
      <!-- Loading state -->
      <div v-if="loading" class="card-detail-panel__loading">
        <div class="card-detail-panel__loading-spinner"></div>
        <span>Loading card...</span>
      </div>

      <template v-else-if="card">
        <!-- Header -->
        <div class="card-detail-panel__header">
          <div class="card-detail-panel__header-left">
            <span class="card-detail-panel__number">#{{ card.card_number }}</span>
            <span
              v-if="currentPhaseName"
              class="card-detail-panel__phase-badge"
            >{{ currentPhaseName }}</span>
          </div>
          <button
            class="card-detail-panel__close"
            :title="$t('detail.close')"
            @click="$emit('close')"
          >
            &times;
          </button>
        </div>

        <!-- Card title -->
        <div class="card-detail-panel__title-row">
          <h2 class="card-detail-panel__title">{{ cardTitle }}</h2>
        </div>

        <!-- SLA section -->
        <div v-if="card.sla_status" class="card-detail-panel__sla">
          <SLABadge :status="card.sla_status" />
          <span class="card-detail-panel__sla-text">{{ slaLabel }}</span>
          <span v-if="card.sla_deadline" class="card-detail-panel__sla-deadline">
            &mdash; Due {{ formatDate(card.sla_deadline) }}
          </span>
        </div>

        <!-- Fields section -->
        <div class="card-detail-panel__section">
          <h4 class="card-detail-panel__section-title">{{ $t('detail.fields') }}</h4>
          <div class="card-detail-panel__fields">
            <div
              v-for="[fieldKey, fieldValue] in cardDataEntries"
              :key="fieldKey"
              class="card-detail-panel__field"
              @click="startEditing(fieldKey)"
            >
              <div class="card-detail-panel__field-label">
                {{ formatFieldLabel(fieldKey) }}
              </div>
              <div class="card-detail-panel__field-value">
                <!-- Edit mode -->
                <input
                  v-if="editingField === fieldKey"
                  :ref="`field-${fieldKey}`"
                  :value="editFieldValue"
                  class="card-detail-panel__field-input"
                  @input="editFieldValue = $event.target.value"
                  @blur="saveField(fieldKey)"
                  @keydown.enter="saveField(fieldKey)"
                  @keydown.esc.stop="cancelEdit"
                  @click.stop
                />
                <!-- View mode -->
                <span v-else class="card-detail-panel__field-display">
                  {{ fieldValue !== null && fieldValue !== undefined && fieldValue !== ''
                    ? String(fieldValue)
                    : '—' }}
                </span>
                <!-- Saving indicator -->
                <span v-if="savingField === fieldKey" class="card-detail-panel__field-saving">
                  {{ $t('detail.saving') }}
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Timeline section -->
        <div class="card-detail-panel__section">
          <h4 class="card-detail-panel__section-title">{{ $t('detail.timeline') }}</h4>
          <CardDetailTimeline
            :history="history"
            :comments="comments"
            @add-comment="onAddComment"
            @add-reply="onAddReply"
          />
        </div>
      </template>

      <!-- Error state -->
      <div v-else-if="!loading" class="card-detail-panel__error">
        Failed to load card details.
        <button @click="loadCard">Retry</button>
      </div>
    </div>
  </div>
</template>

<script>
import SLABadge from '@baserow/modules/pipe/components/kanban/SLABadge'
import CardDetailTimeline from '@baserow/modules/pipe/components/kanban/CardDetailTimeline'
import KanbanService from '@baserow/modules/pipe/services/kanban'

export default {
  name: 'CardDetailPanel',
  components: { SLABadge, CardDetailTimeline },

  props: {
    cardId: {
      type: Number,
      required: true,
    },
    pipeId: {
      type: [Number, String],
      required: true,
    },
  },

  emits: ['close'],

  data() {
    return {
      card: null,
      history: [],
      comments: [],
      loading: true,
      isOpen: false,
      editingField: null,
      editFieldValue: '',
      savingField: null,
    }
  },

  computed: {
    cardTitle() {
      return (
        this.card?.data?.title ||
        this.card?.data?.name ||
        `Card #${this.card?.card_number}`
      )
    },

    cardDataEntries() {
      if (!this.card?.data) return []
      return Object.entries(this.card.data)
    },

    currentPhaseName() {
      const phases = this.$store.getters['pipe/kanban/getPhases']
      if (!this.card?.current_phase) return null
      const phase = phases.find((p) => p.id === this.card.current_phase)
      return phase?.name || null
    },

    slaLabel() {
      const labels = {
        on_time: 'On time',
        on_track: 'On track',
        late: 'Late',
        expired: 'Expired',
      }
      return labels[this.card?.sla_status] || this.card?.sla_status || ''
    },

    service() {
      return KanbanService(this.$client)
    },
  },

  watch: {
    cardId: {
      immediate: true,
      handler(newId) {
        if (newId) this.loadCard()
      },
    },
  },

  mounted() {
    // Trigger slide-in animation
    this.$nextTick(() => {
      this.isOpen = true
    })
    // Listen for Escape key globally
    document.addEventListener('keydown', this.onKeyDown)
  },

  beforeUnmount() {
    document.removeEventListener('keydown', this.onKeyDown)
  },

  methods: {
    async loadCard() {
      this.loading = true
      this.card = null
      this.history = []
      this.comments = []

      try {
        const service = this.service
        const [cardRes, historyRes, commentsRes] = await Promise.all([
          service.fetchCardDetail({ cardId: this.cardId }),
          service.fetchCardHistory({ cardId: this.cardId }),
          service.fetchCardComments({ cardId: this.cardId }),
        ])
        this.card = cardRes.data
        this.history = historyRes.data?.results || historyRes.data || []
        this.comments = commentsRes.data?.results || commentsRes.data || []
      } catch (err) {
        console.error('Failed to load card detail:', err)
        this.card = null
      } finally {
        this.loading = false
      }
    },

    async startEditing(fieldKey) {
      if (this.editingField === fieldKey) return
      this.editingField = fieldKey
      this.editFieldValue = this.card.data[fieldKey] ?? ''

      // Focus input after render
      await this.$nextTick()
      const refName = `field-${fieldKey}`
      const inputEl = this.$refs[refName]
      if (inputEl) {
        const el = Array.isArray(inputEl) ? inputEl[0] : inputEl
        el?.focus()
        el?.select()
      }
    },

    cancelEdit() {
      this.editingField = null
      this.editFieldValue = ''
    },

    async saveField(fieldKey) {
      if (this.editingField !== fieldKey) return
      const newValue = this.editFieldValue

      // Optimistic local update
      const oldValue = this.card.data[fieldKey]
      this.card.data = { ...this.card.data, [fieldKey]: newValue }
      this.editingField = null
      this.savingField = fieldKey

      try {
        const service = this.service
        await service.updateCard({
          cardId: this.cardId,
          data: { [fieldKey]: newValue },
        })

        // Sync board store — UPDATE_CARD takes { card } and merges into existing card
        this.$store.commit('pipe/kanban/UPDATE_CARD', {
          card: { id: this.cardId, data: { ...this.card.data } },
        })
      } catch (err) {
        // Revert on failure
        console.error('Failed to save field:', err)
        this.card.data = { ...this.card.data, [fieldKey]: oldValue }
        this.$store.dispatch('toast/error', {
          title: 'Save failed',
          message: 'Could not save field value. Please try again.',
        })
      } finally {
        this.savingField = null
        this.editFieldValue = ''
      }
    },

    async onAddComment({ message }) {
      try {
        const service = this.service
        await service.createCardComment({ cardId: this.cardId, message })
        // Reload comments
        const res = await service.fetchCardComments({ cardId: this.cardId })
        this.comments = res.data?.results || res.data || []
      } catch (err) {
        console.error('Failed to add comment:', err)
        this.$store.dispatch('toast/error', {
          title: 'Comment failed',
          message: 'Could not post comment. Please try again.',
        })
      }
    },

    async onAddReply({ message, parentId }) {
      try {
        const service = this.service
        await service.createCardComment({
          cardId: this.cardId,
          message,
          parentId,
        })
        // Reload comments
        const res = await service.fetchCardComments({ cardId: this.cardId })
        this.comments = res.data?.results || res.data || []
      } catch (err) {
        console.error('Failed to add reply:', err)
        this.$store.dispatch('toast/error', {
          title: 'Reply failed',
          message: 'Could not post reply. Please try again.',
        })
      }
    },

    formatFieldLabel(key) {
      return key
        .replace(/^field_/, '')
        .replace(/_/g, ' ')
        .replace(/\b\w/g, (c) => c.toUpperCase())
    },

    formatDate(dateStr) {
      if (!dateStr) return ''
      try {
        return new Date(dateStr).toLocaleDateString(undefined, {
          month: 'short',
          day: 'numeric',
          year: 'numeric',
        })
      } catch (e) {
        return dateStr
      }
    },

    onKeyDown(event) {
      if (event.key === 'Escape') {
        this.$emit('close')
      }
    },
  },
}
</script>

<style scoped>
.card-detail-panel {
  position: fixed;
  inset: 0;
  z-index: 100;
  pointer-events: none;
}

.card-detail-panel--open {
  pointer-events: all;
}

/* Semi-transparent backdrop */
.card-detail-panel__backdrop {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.2);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.card-detail-panel--open .card-detail-panel__backdrop {
  opacity: 1;
}

/* Sliding panel */
.card-detail-panel__content {
  position: absolute;
  right: 0;
  top: 0;
  height: 100vh;
  width: 420px;
  max-width: 100vw;
  background: #ffffff;
  box-shadow: -4px 0 24px rgba(0, 0, 0, 0.12);
  transform: translateX(100%);
  transition: transform 0.3s ease;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  z-index: 1;
}

.card-detail-panel--open .card-detail-panel__content {
  transform: translateX(0);
}

/* Loading */
.card-detail-panel__loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 12px;
  color: var(--color-neutral-500, #6b7280);
  font-size: 0.875rem;
}

.card-detail-panel__loading-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--color-neutral-200, #e5e7eb);
  border-top-color: var(--color-primary-600, #4f46e5);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Header */
.card-detail-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px 8px;
  border-bottom: 1px solid var(--color-neutral-100, #f3f4f6);
  position: sticky;
  top: 0;
  background: #ffffff;
  z-index: 2;
}

.card-detail-panel__header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-detail-panel__number {
  font-size: 0.75rem;
  color: var(--color-neutral-400, #9ca3af);
  font-weight: 500;
}

.card-detail-panel__phase-badge {
  font-size: 0.7rem;
  padding: 2px 8px;
  background: var(--color-primary-50, #eef2ff);
  color: var(--color-primary-700, #4338ca);
  border-radius: 12px;
  font-weight: 600;
}

.card-detail-panel__close {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.2rem;
  line-height: 1;
  color: var(--color-neutral-500, #6b7280);
  background: none;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.1s;
}

.card-detail-panel__close:hover {
  background: var(--color-neutral-100, #f3f4f6);
  color: var(--color-neutral-900, #111827);
}

/* Title */
.card-detail-panel__title-row {
  padding: 12px 20px 8px;
}

.card-detail-panel__title {
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-neutral-900, #111827);
  margin: 0;
  line-height: 1.4;
}

/* SLA */
.card-detail-panel__sla {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 20px 12px;
  font-size: 0.8rem;
  color: var(--color-neutral-600, #4b5563);
}

.card-detail-panel__sla-deadline {
  color: var(--color-neutral-400, #9ca3af);
}

/* Sections */
.card-detail-panel__section {
  padding: 12px 20px;
  border-top: 1px solid var(--color-neutral-100, #f3f4f6);
}

.card-detail-panel__section-title {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--color-neutral-400, #9ca3af);
  margin: 0 0 10px;
}

/* Fields */
.card-detail-panel__fields {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.card-detail-panel__field {
  display: grid;
  grid-template-columns: 120px 1fr;
  gap: 8px;
  align-items: start;
  padding: 6px 8px;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.1s;
  min-height: 30px;
}

.card-detail-panel__field:hover {
  background: var(--color-neutral-50, #f9fafb);
}

.card-detail-panel__field-label {
  font-size: 0.75rem;
  color: var(--color-neutral-500, #6b7280);
  font-weight: 500;
  padding-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-detail-panel__field-value {
  position: relative;
}

.card-detail-panel__field-display {
  font-size: 0.8rem;
  color: var(--color-neutral-800, #1f2937);
  display: block;
  word-break: break-word;
  line-height: 1.4;
  padding: 2px 0;
}

.card-detail-panel__field-input {
  width: 100%;
  padding: 3px 6px;
  font-size: 0.8rem;
  border: 2px solid var(--color-primary-400, #818cf8);
  border-radius: 4px;
  outline: none;
  color: var(--color-neutral-800, #1f2937);
  font-family: inherit;
  box-sizing: border-box;
}

.card-detail-panel__field-saving {
  font-size: 0.65rem;
  color: var(--color-neutral-400, #9ca3af);
  position: absolute;
  right: 0;
  top: 0;
}

/* Error */
.card-detail-panel__error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 8px;
  font-size: 0.875rem;
  color: var(--color-neutral-500, #6b7280);
  padding: 32px;
  text-align: center;
}

.card-detail-panel__error button {
  padding: 6px 14px;
  background: var(--color-primary-600, #4f46e5);
  color: #ffffff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.8rem;
}
</style>
