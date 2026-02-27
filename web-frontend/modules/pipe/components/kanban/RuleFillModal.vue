<template>
  <div class="rule-fill-modal" @keydown.esc="cancelAndSave" tabindex="-1">
    <!-- Backdrop -->
    <div class="rule-fill-modal__backdrop" @click="cancelAndSave"></div>

    <!-- Modal -->
    <div class="rule-fill-modal__dialog" role="dialog" aria-modal="true">
      <!-- Header -->
      <div class="rule-fill-modal__header">
        <h3 class="rule-fill-modal__title">
          {{ $t('ruleModal.title', { phase: targetPhaseName }) }}
        </h3>
        <p class="rule-fill-modal__subtitle">Fill the required fields to move this card.</p>
      </div>

      <!-- Fields to fill -->
      <div class="rule-fill-modal__body">
        <div
          v-for="field in missingFields"
          :key="field.field_id"
          class="rule-fill-modal__field"
        >
          <label class="rule-fill-modal__field-label">
            {{ field.field_name }}
            <span class="rule-fill-modal__required">*</span>
          </label>
          <div
            v-if="field.message"
            class="rule-fill-modal__field-hint"
          >{{ field.message }}</div>
          <input
            v-model="fieldValues[field.field_id]"
            class="rule-fill-modal__field-input"
            :class="{ 'rule-fill-modal__field-input--error': fieldErrors[field.field_id] }"
            :placeholder="$t('ruleModal.fieldRequired')"
            type="text"
            @blur="validateField(field.field_id)"
          />
          <div
            v-if="fieldErrors[field.field_id]"
            class="rule-fill-modal__field-error"
          >{{ fieldErrors[field.field_id] }}</div>
        </div>

        <!-- Global error -->
        <div v-if="moveError" class="rule-fill-modal__error">
          {{ moveError }}
        </div>
      </div>

      <!-- Footer -->
      <div class="rule-fill-modal__footer">
        <button
          class="rule-fill-modal__cancel"
          :disabled="submitting"
          @click="cancelAndSave"
        >
          {{ $t('ruleModal.cancel') }}
        </button>
        <button
          class="rule-fill-modal__submit"
          :disabled="submitting || !allFieldsFilled"
          @click="submit"
        >
          {{ submitting ? $t('ruleModal.movingCard') : $t('ruleModal.submit') }}
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import KanbanService from '@baserow/modules/pipe/services/kanban'

export default {
  name: 'RuleFillModal',

  props: {
    card: {
      type: Object,
      required: true,
    },
    targetPhaseId: {
      type: Number,
      required: true,
    },
    targetPhaseName: {
      type: String,
      default: '',
    },
    missingFields: {
      type: Array,
      default: () => [],
    },
  },

  emits: ['close', 'moved'],

  data() {
    return {
      fieldValues: this.initFieldValues(),
      fieldErrors: {},
      moveError: null,
      submitting: false,
    }
  },

  computed: {
    allFieldsFilled() {
      return this.missingFields.every(
        (f) => this.fieldValues[f.field_id] !== undefined &&
               String(this.fieldValues[f.field_id]).trim() !== ''
      )
    },

    service() {
      return KanbanService(this.$client)
    },

    sourcePhaseId() {
      const stacks = this.$store.state['pipe/kanban']?.stacks || {}
      for (const [phaseId, stack] of Object.entries(stacks)) {
        if (stack.results.some((c) => c.id === this.card.id)) {
          return Number(phaseId)
        }
      }
      return null
    },
  },

  mounted() {
    this.$nextTick(() => {
      const firstInput = this.$el.querySelector('input')
      firstInput?.focus()
    })
    document.addEventListener('keydown', this.onKeyDown)
  },

  beforeUnmount() {
    document.removeEventListener('keydown', this.onKeyDown)
  },

  methods: {
    initFieldValues() {
      const values = {}
      for (const field of this.missingFields || []) {
        values[field.field_id] = this.card?.data?.[String(field.field_id)] || ''
      }
      return values
    },

    async submit() {
      if (this.submitting || !this.allFieldsFilled) return

      this.submitting = true
      this.moveError = null
      this.fieldErrors = {}

      try {
        const patchData = {}
        for (const field of this.missingFields) {
          patchData[String(field.field_id)] = this.fieldValues[field.field_id]
        }
        await this.service.updateCard({
          cardId: this.card.id,
          data: patchData,
        })

        const { data: movedCard } = await this.service.moveCard({
          cardId: this.card.id,
          toPhaseId: this.targetPhaseId,
        })

        const fromPhaseId = this.sourcePhaseId
        if (fromPhaseId) {
          this.$store.commit('pipe/kanban/MOVE_CARD_BETWEEN_PHASES', {
            card: movedCard,
            fromPhaseId,
            toPhaseId: this.targetPhaseId,
          })
        }

        this.$emit('moved', movedCard)
        this.$emit('close')
      } catch (err) {
        const errCode = err?.response?.data?.error
        const errorDetail = err?.response?.data?.detail

        if (errCode === 'ERROR_PHASE_RULE_VIOLATION') {
          this.moveError = this.$t('ruleModal.moveError')
          const remaining = err?.response?.data?.failed_rules || []
          for (const f of remaining) {
            this.fieldErrors[f.field_id] = f.message || this.$t('ruleModal.fieldRequired')
          }
        } else {
          this.moveError = errorDetail || this.$t('ruleModal.moveError')
        }
      } finally {
        this.submitting = false
      }
    },

    validateField(fieldId) {
      const val = this.fieldValues[fieldId]
      if (val === undefined || String(val).trim() === '') {
        this.fieldErrors = { ...this.fieldErrors, [String(fieldId)]: this.$t('ruleModal.fieldRequired') }
      } else {
        const { [String(fieldId)]: _, ...rest } = this.fieldErrors
        this.fieldErrors = rest
      }
    },

    async cancelAndSave() {
      // Save any typed values before closing (locked decision: partial save on cancel)
      const patchData = {}
      for (const field of this.missingFields) {
        const val = this.fieldValues[field.field_id]
        if (val !== undefined && String(val).trim() !== '') {
          patchData[String(field.field_id)] = val
        }
      }
      if (Object.keys(patchData).length > 0 && !this.submitting) {
        try {
          await this.service.updateCard({ cardId: this.card.id, data: patchData })
          // UPDATE_CARD_IN_STACK does not exist; board will refresh on next fetch
        } catch (_) {
          // Silent — cancel should not surface save errors
        }
      }
      this.$emit('close')
    },

    onKeyDown(event) {
      if (event.key === 'Escape') {
        this.cancelAndSave()
      }
    },
  },
}
</script>

<style scoped>
.rule-fill-modal {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
}

.rule-fill-modal__backdrop {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.3);
  backdrop-filter: blur(4px);
}

.rule-fill-modal__dialog {
  position: relative;
  z-index: 1;
  background: #ffffff;
  border-radius: 14px;
  box-shadow: 0 20px 60px rgba(15, 23, 42, 0.16), 0 4px 12px rgba(15, 23, 42, 0.06);
  width: 460px;
  max-width: calc(100vw - 32px);
  max-height: calc(100vh - 64px);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  animation: modalSlideIn 0.25s cubic-bezier(0.32, 0.72, 0, 1);
}

@keyframes modalSlideIn {
  from {
    opacity: 0;
    transform: translateY(8px) scale(0.98);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.rule-fill-modal__header {
  padding: 24px 28px 14px;
  border-bottom: 1px solid #f1f5f9;
}

.rule-fill-modal__title {
  font-size: 1.5rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0;
  line-height: 1.35;
  letter-spacing: -0.025em;
}

.rule-fill-modal__subtitle {
  font-size: 1.2rem;
  color: #64748b;
  margin: 4px 0 0;
  font-weight: 450;
}

.rule-fill-modal__body {
  padding: 20px 28px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  flex: 1;
}

.rule-fill-modal__field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.rule-fill-modal__field-label {
  font-size: 1.25rem;
  font-weight: 600;
  color: #334155;
}

.rule-fill-modal__required {
  color: #ef4444;
  margin-left: 2px;
}

.rule-fill-modal__field-hint {
  font-size: 1.15rem;
  color: #94a3b8;
  font-weight: 450;
}

.rule-fill-modal__field-input {
  padding: 10px 14px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.3rem;
  font-family: inherit;
  color: #0f172a;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
  box-sizing: border-box;
  width: 100%;
}

.rule-fill-modal__field-input:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
}

.rule-fill-modal__field-input--error {
  border-color: #ef4444;
}

.rule-fill-modal__field-input--error:focus {
  border-color: #ef4444;
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.1);
}

.rule-fill-modal__field-error {
  font-size: 1.15rem;
  color: #dc2626;
  font-weight: 500;
}

.rule-fill-modal__error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  padding: 12px 14px;
  font-size: 1.25rem;
  color: #991b1b;
  font-weight: 450;
}

.rule-fill-modal__footer {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  padding: 14px 28px 24px;
  border-top: 1px solid #f1f5f9;
}

.rule-fill-modal__cancel {
  padding: 9px 18px;
  font-size: 1.25rem;
  font-weight: 500;
  background: #ffffff;
  color: #334155;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s;
}

.rule-fill-modal__cancel:hover:not(:disabled) {
  background: #f8fafc;
}

.rule-fill-modal__cancel:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.rule-fill-modal__submit {
  padding: 9px 18px;
  font-size: 1.25rem;
  font-weight: 600;
  background: #0d9488;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s;
}

.rule-fill-modal__submit:hover:not(:disabled) {
  background: #0f766e;
}

.rule-fill-modal__submit:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>
