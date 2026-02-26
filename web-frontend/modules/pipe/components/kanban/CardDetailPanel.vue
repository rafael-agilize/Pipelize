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
          <div class="card-detail-panel__sla-header">
            <SLABadge :status="card.sla_status" />
            <span class="card-detail-panel__sla-text">{{ slaLabel }}</span>
            <span v-if="timeRemaining" class="card-detail-panel__sla-remaining">
              {{ timeRemaining }}
            </span>
          </div>

          <!-- Phase deadline -->
          <div v-if="card.sla_phase_deadline" class="card-detail-panel__sla-detail">
            <span class="card-detail-panel__sla-detail-label">{{ $t('detail.phaseDeadline') }}</span>
            <span class="card-detail-panel__sla-detail-value">{{ formatDateTime(card.sla_phase_deadline) }}</span>
          </div>

          <!-- Pipe deadline -->
          <div v-if="card.sla_pipe_deadline" class="card-detail-panel__sla-detail">
            <span class="card-detail-panel__sla-detail-label">{{ $t('detail.pipeDeadline') }}</span>
            <span class="card-detail-panel__sla-detail-value">{{ formatDateTime(card.sla_pipe_deadline) }}</span>
          </div>

          <!-- Phase transition history (SLA timeline) -->
          <div v-if="phaseTransitions.length" class="card-detail-panel__sla-timeline">
            <div
              v-for="(entry, idx) in phaseTransitions"
              :key="idx"
              class="card-detail-panel__sla-timeline-entry"
            >
              <span class="card-detail-panel__sla-timeline-dot"></span>
              <span class="card-detail-panel__sla-timeline-text">
                {{ entry.metadata.from_phase_name }} &rarr; {{ entry.metadata.to_phase_name }}
              </span>
              <span class="card-detail-panel__sla-timeline-time">
                {{ formatDateTime(entry.timestamp) }}
              </span>
            </div>
          </div>
        </div>

        <!-- Fields section -->
        <div class="card-detail-panel__section">
          <h4 class="card-detail-panel__section-title">{{ $t('detail.fields') }}</h4>
          <div class="card-detail-panel__fields">
            <div
              v-for="field in pipeFields"
              :key="field.id"
              class="card-detail-panel__field"
              @click="startEditing(String(field.id))"
            >
              <div class="card-detail-panel__field-label">
                {{ field.name }}
                <span v-if="field.required" class="card-detail-panel__field-required">*</span>
              </div>
              <div class="card-detail-panel__field-value">
                <!-- Edit mode -->
                <template v-if="editingField === String(field.id)">
                  <select
                    v-if="field.field_type === 'select'"
                    :ref="`field-${field.id}`"
                    :value="editFieldValue"
                    class="card-detail-panel__field-input"
                    @change="editFieldValue = $event.target.value; saveField(String(field.id))"
                    @blur="saveField(String(field.id))"
                    @keydown.esc.stop="cancelEdit"
                    @click.stop
                  >
                    <option value="">—</option>
                    <option
                      v-for="opt in (field.options?.choices || [])"
                      :key="opt"
                      :value="opt"
                    >{{ opt }}</option>
                  </select>
                  <input
                    v-else
                    :ref="`field-${field.id}`"
                    :value="editFieldValue"
                    :type="fieldInputType(field)"
                    :step="field.field_type === 'number' || field.field_type === 'currency' ? 'any' : undefined"
                    class="card-detail-panel__field-input"
                    @input="editFieldValue = $event.target.value"
                    @blur="saveField(String(field.id))"
                    @keydown.enter="saveField(String(field.id))"
                    @keydown.esc.stop="cancelEdit"
                    @click.stop
                  />
                </template>
                <!-- View mode -->
                <span v-else class="card-detail-panel__field-display">
                  <template v-if="field.field_type === 'currency'">
                    {{ formatCurrency(getFieldValue(field), field) }}
                  </template>
                  <template v-else>
                    {{ getFieldValue(field) || '—' }}
                  </template>
                </span>
                <!-- Saving indicator -->
                <span v-if="savingField === String(field.id)" class="card-detail-panel__field-saving">
                  {{ $t('detail.saving') }}
                </span>
              </div>
            </div>
          </div>
          <!-- Add field button -->
          <AddFieldInline
            v-if="showAddField"
            @save="onAddField"
            @cancel="showAddField = false"
          />
          <button
            v-else
            class="card-detail-panel__add-field-btn"
            @click="showAddField = true"
          >
            + {{ $t('detail.addField') }}
          </button>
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
import AddFieldInline from '@baserow/modules/pipe/components/kanban/AddFieldInline'
import KanbanService from '@baserow/modules/pipe/services/kanban'

export default {
  name: 'CardDetailPanel',
  components: { SLABadge, CardDetailTimeline, AddFieldInline },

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
      showAddField: false,
    }
  },

  computed: {
    cardTitle() {
      // Use the first text field's value as title, fall back to card number
      const fields = this.pipeFields
      if (fields.length > 0 && this.card?.data) {
        const firstField = fields[0]
        const val = this.card.data[String(firstField.id)]
        if (val) return String(val)
      }
      return `Card #${this.card?.card_number}`
    },

    pipeFields() {
      return this.$store.getters['pipe/kanban/getFields'] || []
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
        approaching: 'Approaching deadline',
        late: 'Late',
        expired: 'Expired',
      }
      return labels[this.card?.sla_status] || this.card?.sla_status || ''
    },

    timeRemaining() {
      const seconds = this.card?.sla_time_remaining_seconds
      if (seconds == null) return null
      if (seconds <= 0) return 'Overdue'
      const hours = Math.floor(seconds / 3600)
      const minutes = Math.floor((seconds % 3600) / 60)
      if (hours > 24) {
        const days = Math.floor(hours / 24)
        const remainHours = hours % 24
        return `${days}d ${remainHours}h remaining`
      }
      if (hours > 0) return `${hours}h ${minutes}m remaining`
      return `${minutes}m remaining`
    },

    phaseTransitions() {
      return this.history.filter((e) => e.event_type === 'phase_changed')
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

    getFieldValue(field) {
      if (!this.card?.data) return ''
      const val = this.card.data[String(field.id)]
      if (val === null || val === undefined) return ''
      return String(val)
    },

    fieldInputType(field) {
      const typeMap = {
        text: 'text',
        number: 'number',
        currency: 'number',
        date: 'date',
        email: 'email',
        url: 'url',
        phone: 'tel',
        cpf: 'text',
        cnpj: 'text',
        assignee: 'text',
        select: 'text',
      }
      return typeMap[field.field_type] || 'text'
    },

    formatCurrency(value, field) {
      if (!value && value !== 0) return '—'
      const currency = field.options?.currency || 'BRL'
      try {
        return new Intl.NumberFormat('pt-BR', { style: 'currency', currency }).format(Number(value))
      } catch {
        return value
      }
    },

    async onAddField({ name, fieldType, options }) {
      try {
        await this.$store.dispatch('pipe/kanban/createField', {
          name,
          fieldType,
          options: options || {},
        })
        this.showAddField = false
      } catch (err) {
        console.error('Failed to create field:', err)
        this.$store.dispatch('toast/error', {
          title: 'Error',
          message: 'Could not create field. Please try again.',
        })
      }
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

    formatDateTime(dateStr) {
      if (!dateStr) return ''
      try {
        return new Date(dateStr).toLocaleString(undefined, {
          month: 'short',
          day: 'numeric',
          year: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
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
  background: rgba(0, 0, 0, 0.15);
  backdrop-filter: blur(2px);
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
  width: 460px;
  max-width: 100vw;
  background: #ffffff;
  box-shadow: -8px 0 40px rgba(0, 0, 0, 0.1), -2px 0 8px rgba(0, 0, 0, 0.04);
  transform: translateX(100%);
  transition: transform 0.32s cubic-bezier(0.4, 0, 0.2, 1);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  z-index: 1;
}

.card-detail-panel--open .card-detail-panel__content {
  transform: translateX(0);
}

/* Custom scrollbar */
.card-detail-panel__content::-webkit-scrollbar {
  width: 5px;
}

.card-detail-panel__content::-webkit-scrollbar-track {
  background: transparent;
}

.card-detail-panel__content::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.1);
  border-radius: 3px;
}

/* Loading */
.card-detail-panel__loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 14px;
  color: #9ca3af;
  font-size: 1.75rem;
  font-weight: 450;
}

.card-detail-panel__loading-spinner {
  width: 28px;
  height: 28px;
  border: 2.5px solid #f3f4f6;
  border-top-color: #6366f1;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Header */
.card-detail-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px 12px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
  position: sticky;
  top: 0;
  background: #ffffff;
  z-index: 2;
}

.card-detail-panel__header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.card-detail-panel__number {
  font-size: 1.25rem;
  color: #9ca3af;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.card-detail-panel__phase-badge {
  font-size: 1.15rem;
  padding: 3px 10px;
  background: #f0f0ff;
  color: #6366f1;
  border-radius: 8px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.card-detail-panel__close {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.95rem;
  line-height: 1;
  color: #9ca3af;
  background: none;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}

.card-detail-panel__close:hover {
  background: #f3f4f6;
  color: #1a1d21;
}

/* Title */
.card-detail-panel__title-row {
  padding: 16px 24px 10px;
}

.card-detail-panel__title {
  font-size: 1.75rem;
  font-weight: 650;
  color: #1a1d21;
  margin: 0;
  line-height: 1.4;
  letter-spacing: -0.02em;
}

/* SLA */
.card-detail-panel__sla {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 0 24px 14px;
  font-size: 1.3rem;
  color: #4b5563;
  font-weight: 450;
}

.card-detail-panel__sla-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-detail-panel__sla-remaining {
  margin-left: auto;
  font-size: 1.1rem;
  color: #6b7280;
  font-weight: 500;
}

.card-detail-panel__sla-detail {
  display: flex;
  justify-content: space-between;
  padding: 4px 0;
  font-size: 1.15rem;
}

.card-detail-panel__sla-detail-label {
  color: #6b7280;
  font-weight: 500;
}

.card-detail-panel__sla-detail-value {
  color: #1a1d21;
  font-weight: 450;
}

.card-detail-panel__sla-timeline {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid rgba(0, 0, 0, 0.05);
}

.card-detail-panel__sla-timeline-entry {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
  font-size: 1.1rem;
}

.card-detail-panel__sla-timeline-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #d1d5db;
  flex-shrink: 0;
}

.card-detail-panel__sla-timeline-text {
  color: #4b5563;
  font-weight: 450;
}

.card-detail-panel__sla-timeline-time {
  margin-left: auto;
  color: #9ca3af;
  font-size: 1.05rem;
  white-space: nowrap;
}

/* Sections */
.card-detail-panel__section {
  padding: 16px 24px;
  border-top: 1px solid rgba(0, 0, 0, 0.05);
}

.card-detail-panel__section-title {
  font-size: 1.1rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #b0b5be;
  margin: 0 0 12px;
}

/* Fields */
.card-detail-panel__fields {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.card-detail-panel__field {
  display: grid;
  grid-template-columns: 130px 1fr;
  gap: 10px;
  align-items: start;
  padding: 8px 10px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s;
  min-height: 34px;
}

.card-detail-panel__field:hover {
  background: #f8f9fa;
}

.card-detail-panel__field-label {
  font-size: 1.25rem;
  color: #6b7280;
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
  font-size: 1.3rem;
  color: #1a1d21;
  display: block;
  word-break: break-word;
  line-height: 1.45;
  padding: 2px 0;
  font-weight: 450;
}

.card-detail-panel__field-input {
  width: 100%;
  padding: 5px 8px;
  font-size: 1.3rem;
  border: 2px solid #6366f1;
  border-radius: 8px;
  outline: none;
  color: #1a1d21;
  font-family: inherit;
  box-sizing: border-box;
  transition: box-shadow 0.15s;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}

.card-detail-panel__field-saving {
  font-size: 1.1rem;
  color: #9ca3af;
  position: absolute;
  right: 0;
  top: 0;
  font-weight: 500;
}

.card-detail-panel__field-required {
  color: #ef4444;
  font-size: 1.15rem;
}

.card-detail-panel__add-field-btn {
  display: block;
  width: 100%;
  padding: 10px;
  margin-top: 10px;
  font-size: 1.3rem;
  font-weight: 500;
  color: #6366f1;
  background: none;
  border: 1.5px dashed rgba(99, 102, 241, 0.25);
  border-radius: 10px;
  cursor: pointer;
  text-align: center;
  transition: background 0.15s, border-color 0.15s;
}

.card-detail-panel__add-field-btn:hover {
  background: #f5f3ff;
  border-color: rgba(99, 102, 241, 0.5);
}

/* Error */
.card-detail-panel__error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 12px;
  font-size: 1.75rem;
  color: #9ca3af;
  padding: 40px;
  text-align: center;
  font-weight: 450;
}

.card-detail-panel__error button {
  padding: 8px 18px;
  background: #6366f1;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 1.3rem;
  font-weight: 550;
  transition: background 0.15s;
}

.card-detail-panel__error button:hover {
  background: #5558e6;
}
</style>
