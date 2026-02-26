<template>
  <div class="rule-fill-modal" @keydown.esc="$emit('close')" tabindex="-1">
    <!-- Backdrop -->
    <div class="rule-fill-modal__backdrop" @click="$emit('close')"></div>

    <!-- Modal -->
    <div class="rule-fill-modal__dialog" role="dialog" aria-modal="true">
      <!-- Header -->
      <div class="rule-fill-modal__header">
        <h3 class="rule-fill-modal__title">
          {{ $t('ruleModal.title', { phase: targetPhaseName }) }}
        </h3>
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
            :placeholder="$t('ruleModal.fieldRequired')"
            type="text"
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
          @click="$emit('close')"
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
      // Array of { field_id, field_name, message }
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
      // Find which phase the card is currently in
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
    // Trap focus in modal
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
        // Pre-populate with existing card data if available
        values[field.field_id] =
          this.card?.data?.[`field_${field.field_id}`] ||
          this.card?.data?.[field.field_id] ||
          ''
      }
      return values
    },

    async submit() {
      if (this.submitting || !this.allFieldsFilled) return

      this.submitting = true
      this.moveError = null
      this.fieldErrors = {}

      try {
        // Step 1: Patch the card with the new field values
        const patchData = {}
        for (const field of this.missingFields) {
          patchData[field.field_id] = this.fieldValues[field.field_id]
        }
        await this.service.updateCard({
          cardId: this.card.id,
          data: patchData,
        })

        // Step 2: Move the card to the target phase
        const { data: movedCard } = await this.service.moveCard({
          cardId: this.card.id,
          toPhaseId: this.targetPhaseId,
        })

        // Step 3: Commit move to Vuex store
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
          // Still has rule violations — show remaining fields
          this.moveError = this.$t('ruleModal.moveError')
          const remaining = err?.response?.data?.missing_fields || []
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

    onKeyDown(event) {
      if (event.key === 'Escape') {
        this.$emit('close')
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
  background: rgba(0, 0, 0, 0.4);
}

.rule-fill-modal__dialog {
  position: relative;
  z-index: 1;
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
  width: 460px;
  max-width: calc(100vw - 32px);
  max-height: calc(100vh - 64px);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.rule-fill-modal__header {
  padding: 20px 24px 12px;
  border-bottom: 1px solid var(--color-neutral-100, #f3f4f6);
}

.rule-fill-modal__title {
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-neutral-900, #111827);
  margin: 0;
  line-height: 1.4;
}

.rule-fill-modal__body {
  padding: 16px 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  flex: 1;
}

.rule-fill-modal__field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.rule-fill-modal__field-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--color-neutral-700, #374151);
}

.rule-fill-modal__required {
  color: var(--color-error-500, #ef4444);
  margin-left: 2px;
}

.rule-fill-modal__field-hint {
  font-size: 0.75rem;
  color: var(--color-neutral-500, #6b7280);
}

.rule-fill-modal__field-input {
  padding: 8px 10px;
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 6px;
  font-size: 0.875rem;
  font-family: inherit;
  color: var(--color-neutral-800, #1f2937);
  outline: none;
  transition: border-color 0.15s;
  box-sizing: border-box;
  width: 100%;
}

.rule-fill-modal__field-input:focus {
  border-color: var(--color-primary-500, #6366f1);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}

.rule-fill-modal__field-error {
  font-size: 0.75rem;
  color: var(--color-error-600, #dc2626);
}

.rule-fill-modal__error {
  background: var(--color-error-50, #fef2f2);
  border: 1px solid var(--color-error-200, #fecaca);
  border-radius: 6px;
  padding: 10px 12px;
  font-size: 0.8rem;
  color: var(--color-error-700, #b91c1c);
}

.rule-fill-modal__footer {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  padding: 12px 24px 20px;
  border-top: 1px solid var(--color-neutral-100, #f3f4f6);
}

.rule-fill-modal__cancel {
  padding: 8px 16px;
  font-size: 0.875rem;
  background: #ffffff;
  color: var(--color-neutral-700, #374151);
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 6px;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.1s;
}

.rule-fill-modal__cancel:hover:not(:disabled) {
  background: var(--color-neutral-50, #f9fafb);
}

.rule-fill-modal__cancel:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.rule-fill-modal__submit {
  padding: 8px 16px;
  font-size: 0.875rem;
  font-weight: 600;
  background: var(--color-primary-600, #4f46e5);
  color: #ffffff;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.1s;
}

.rule-fill-modal__submit:hover:not(:disabled) {
  background: var(--color-primary-700, #4338ca);
}

.rule-fill-modal__submit:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
