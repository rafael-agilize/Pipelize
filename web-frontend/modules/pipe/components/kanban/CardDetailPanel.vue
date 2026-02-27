<template>
  <div
    class="card-detail-panel"
    :class="{ 'card-detail-panel--open': isOpen }"
    @keydown.esc="$emit('close')"
    tabindex="-1"
  >
    <!-- Backdrop overlay -->
    <div class="card-detail-panel__backdrop" @click="$emit('close')"></div>

    <!-- Panel content -->
    <div class="card-detail-panel__content">
      <!-- Loading state -->
      <div v-if="loading" class="card-detail-panel__loading">
        <div class="card-detail-panel__loading-orbit">
          <span class="card-detail-panel__loading-dot"></span>
          <span class="card-detail-panel__loading-dot"></span>
          <span class="card-detail-panel__loading-dot"></span>
        </div>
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
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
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

          <!-- Phase transition history -->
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
                    <option value="">--</option>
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
                    {{ getFieldValue(field) || '--' }}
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

    pendingComment() {
      return this.$store.state['pipe/kanban'].pendingComment
    },
  },

  watch: {
    cardId: {
      immediate: true,
      handler(newId) {
        if (newId) this.loadCard()
      },
    },

    pendingComment(val) {
      if (!val || val.cardId !== this.cardId) return

      const exists = this.comments.some((c) => c.id === val.comment.id)
      if (!exists) {
        this.comments = [...this.comments, val.comment]
      }
      this.$store.commit('pipe/kanban/CLEAR_PENDING_COMMENT')
    },
  },

  mounted() {
    this.$nextTick(() => {
      this.isOpen = true
    })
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

        this.$store.commit('pipe/kanban/UPDATE_CARD', {
          card: { id: this.cardId, data: { ...this.card.data } },
        })
      } catch (err) {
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
      if (!value && value !== 0) return '--'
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

.card-detail-panel__backdrop {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.2);
  backdrop-filter: blur(4px) saturate(1.2);
  opacity: 0;
  transition: opacity 0.35s ease;
}

.card-detail-panel--open .card-detail-panel__backdrop {
  opacity: 1;
}

.card-detail-panel__content {
  position: absolute;
  right: 0;
  top: 0;
  height: 100vh;
  width: 500px;
  max-width: 100vw;
  background: #ffffff;
  box-shadow: -12px 0 48px rgba(15, 23, 42, 0.1), -2px 0 8px rgba(15, 23, 42, 0.04);
  transform: translateX(100%);
  transition: transform 0.45s cubic-bezier(0.34, 1.56, 0.64, 1);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  z-index: 1;
}

.card-detail-panel--open .card-detail-panel__content {
  transform: translateX(0);
}

.card-detail-panel__content::-webkit-scrollbar {
  width: 4px;
}

.card-detail-panel__content::-webkit-scrollbar-track {
  background: transparent;
}

.card-detail-panel__content::-webkit-scrollbar-thumb {
  background: rgba(15, 23, 42, 0.08);
  border-radius: 2px;
}

/* Loading */
.card-detail-panel__loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 14px;
  color: #94a3b8;
  font-size: 1.3rem;
  font-weight: 450;
}

/* Orbiting dots loader */
.card-detail-panel__loading-orbit {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 24px;
}

.card-detail-panel__loading-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #0d9488;
  animation: orbitDot 1.4s ease-in-out infinite;
}

.card-detail-panel__loading-dot:nth-child(1) {
  animation-delay: 0s;
}

.card-detail-panel__loading-dot:nth-child(2) {
  animation-delay: 0.16s;
}

.card-detail-panel__loading-dot:nth-child(3) {
  animation-delay: 0.32s;
}

@keyframes orbitDot {
  0%, 80%, 100% {
    transform: scale(0.4);
    opacity: 0.3;
  }
  40% {
    transform: scale(1) translateY(-6px);
    opacity: 1;
    box-shadow: 0 0 10px rgba(13, 148, 136, 0.3);
  }
}

/* Header — staggered reveal */
.card-detail-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 24px 12px;
  border-bottom: 1px solid #f1f5f9;
  position: sticky;
  top: 0;
  background: #ffffff;
  z-index: 2;
  animation: panelReveal 0.5s cubic-bezier(0.16, 1, 0.3, 1) 0.1s both;
}

@keyframes panelReveal {
  from {
    opacity: 0;
    transform: translateY(8px);
    filter: blur(2px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
    filter: blur(0);
  }
}

.card-detail-panel__header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.card-detail-panel__number {
  font-size: 1.2rem;
  color: #94a3b8;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.card-detail-panel__phase-badge {
  font-size: 1.1rem;
  padding: 3px 10px;
  background: #f0fdfa;
  color: #0d9488;
  border-radius: 6px;
  font-weight: 600;
  letter-spacing: -0.01em;
  position: relative;
  overflow: hidden;
}

.card-detail-panel__phase-badge::after {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(13, 148, 136, 0.08), transparent);
  animation: badgeShine 3s ease-in-out infinite;
}

@keyframes badgeShine {
  0% { left: -100%; }
  50% { left: 100%; }
  100% { left: 100%; }
}

.card-detail-panel__close {
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  background: none;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s, color 0.2s, transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.card-detail-panel__close:hover {
  background: #f1f5f9;
  color: #0f172a;
  transform: rotate(90deg) scale(1.1);
}

.card-detail-panel__close:active {
  transform: rotate(90deg) scale(0.9);
  transition-duration: 0.08s;
}

/* Title */
.card-detail-panel__title-row {
  padding: 14px 24px 10px;
  animation: panelReveal 0.5s cubic-bezier(0.16, 1, 0.3, 1) 0.18s both;
}

.card-detail-panel__title {
  font-size: 1.65rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0;
  line-height: 1.35;
  letter-spacing: -0.025em;
}

/* SLA */
.card-detail-panel__sla {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 0 24px 14px;
  font-size: 1.25rem;
  color: #475569;
  font-weight: 450;
  animation: panelReveal 0.5s cubic-bezier(0.16, 1, 0.3, 1) 0.26s both;
}

.card-detail-panel__sla-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-detail-panel__sla-remaining {
  margin-left: auto;
  font-size: 1.1rem;
  color: #64748b;
  font-weight: 500;
}

.card-detail-panel__sla-detail {
  display: flex;
  justify-content: space-between;
  padding: 4px 0;
  font-size: 1.15rem;
}

.card-detail-panel__sla-detail-label {
  color: #64748b;
  font-weight: 500;
}

.card-detail-panel__sla-detail-value {
  color: #0f172a;
  font-weight: 450;
}

.card-detail-panel__sla-timeline {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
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
  background: #0d9488;
  flex-shrink: 0;
  box-shadow: 0 0 6px rgba(13, 148, 136, 0.3);
  animation: timelineDotPulse 2s ease-in-out infinite;
}

@keyframes timelineDotPulse {
  0%, 100% { box-shadow: 0 0 4px rgba(13, 148, 136, 0.2); transform: scale(1); }
  50% { box-shadow: 0 0 10px rgba(13, 148, 136, 0.4); transform: scale(1.3); }
}

.card-detail-panel__sla-timeline-text {
  color: #475569;
  font-weight: 450;
}

.card-detail-panel__sla-timeline-time {
  margin-left: auto;
  color: #94a3b8;
  font-size: 1.05rem;
  white-space: nowrap;
}

/* Sections — staggered entry */
.card-detail-panel__section {
  padding: 16px 24px;
  border-top: 1px solid #f1f5f9;
  animation: panelReveal 0.5s cubic-bezier(0.16, 1, 0.3, 1) 0.34s both;
}

.card-detail-panel__section + .card-detail-panel__section {
  animation-delay: 0.42s;
}

.card-detail-panel__section-title {
  font-size: 1.05rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #94a3b8;
  margin: 0 0 12px;
  position: relative;
  display: inline-block;
}

.card-detail-panel__section-title::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 0;
  height: 1.5px;
  background: linear-gradient(90deg, #0d9488, transparent);
  animation: titleUnderline 0.6s cubic-bezier(0.16, 1, 0.3, 1) 0.5s forwards;
}

@keyframes titleUnderline {
  to { width: 100%; }
}

/* Fields */
.card-detail-panel__fields {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.card-detail-panel__field {
  display: grid;
  grid-template-columns: 130px 1fr;
  gap: 10px;
  align-items: start;
  padding: 8px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
  min-height: 34px;
}

.card-detail-panel__field:hover {
  background: #f8fafc;
}

.card-detail-panel__field-label {
  font-size: 1.2rem;
  color: #64748b;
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
  font-size: 1.25rem;
  color: #0f172a;
  display: block;
  word-break: break-word;
  line-height: 1.45;
  padding: 2px 0;
  font-weight: 450;
}

.card-detail-panel__field-input {
  width: 100%;
  padding: 5px 8px;
  font-size: 1.25rem;
  border: 2px solid #0d9488;
  border-radius: 6px;
  outline: none;
  color: #0f172a;
  font-family: inherit;
  box-sizing: border-box;
  transition: box-shadow 0.2s;
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
  animation: fieldEditAppear 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes fieldEditAppear {
  from {
    opacity: 0;
    transform: scaleY(0.9);
    box-shadow: 0 0 0 0 rgba(13, 148, 136, 0);
  }
  to {
    opacity: 1;
    transform: scaleY(1);
    box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
  }
}

.card-detail-panel__field-saving {
  font-size: 1.05rem;
  color: #94a3b8;
  position: absolute;
  right: 0;
  top: 0;
  font-weight: 500;
}

.card-detail-panel__field-required {
  color: #ef4444;
  font-size: 1.1rem;
}

.card-detail-panel__add-field-btn {
  display: block;
  width: 100%;
  padding: 10px;
  margin-top: 10px;
  font-size: 1.25rem;
  font-weight: 500;
  color: #0d9488;
  background: none;
  border: 1.5px dashed rgba(13, 148, 136, 0.25);
  border-radius: 8px;
  cursor: pointer;
  text-align: center;
  transition: background 0.15s, border-color 0.15s;
}

.card-detail-panel__add-field-btn:hover {
  background: #f0fdfa;
  border-color: rgba(13, 148, 136, 0.5);
}

/* Error */
.card-detail-panel__error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 12px;
  font-size: 1.3rem;
  color: #94a3b8;
  padding: 40px;
  text-align: center;
  font-weight: 450;
}

.card-detail-panel__error button {
  padding: 8px 18px;
  background: #0d9488;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1.25rem;
  font-weight: 550;
  transition: background 0.15s;
}

.card-detail-panel__error button:hover {
  background: #0f766e;
}
</style>
