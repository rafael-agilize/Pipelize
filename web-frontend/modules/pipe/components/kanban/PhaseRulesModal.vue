<template>
  <div class="phase-rules-modal" tabindex="-1" @keydown.esc="$emit('close')">
    <div class="phase-rules-modal__backdrop" @click="$emit('close')"></div>
    <div class="phase-rules-modal__dialog" role="dialog" aria-modal="true">
      <!-- Header -->
      <div class="phase-rules-modal__header">
        <h3 class="phase-rules-modal__title">
          {{ $t('phaseRules.title', { phase: phase.name }) }}
        </h3>
        <button class="phase-rules-modal__close-btn" @click="$emit('close')">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
            <path d="M18 6 6 18M6 6l12 12"/>
          </svg>
        </button>
      </div>

      <!-- Body -->
      <div class="phase-rules-modal__body">
        <!-- Loading state -->
        <div v-if="loading" class="phase-rules-modal__loading">
          {{ $t('pipeSettings.loading') }}
        </div>

        <!-- Empty state -->
        <div v-else-if="rules.length === 0 && !addingRule" class="phase-rules-modal__empty">
          <p class="phase-rules-modal__empty-title">{{ $t('phaseRules.noRules') }}</p>
          <p class="phase-rules-modal__empty-hint">{{ $t('phaseRules.noRulesHint') }}</p>
        </div>

        <!-- Rule cards — draggable for reorder, clickable to expand inline edit -->
        <div v-else-if="rules.length > 0" class="phase-rules-modal__list">
          <div
            v-for="(rule, index) in rules"
            :key="rule.id"
            class="phase-rules-modal__rule-card"
            :class="{
              'phase-rules-modal__rule-card--inactive': !rule.is_active,
              'phase-rules-modal__rule-card--expanded': expandedRuleId === rule.id,
              'phase-rules-modal__rule-card--drag-over': dragOverIndex === index,
            }"
            draggable="true"
            @dragstart="onDragStart(index, $event)"
            @dragover.prevent="onDragOver(index)"
            @drop="onDrop(index)"
            @dragend="onDragEnd"
          >
            <!-- Collapsed summary (click to expand) -->
            <div class="phase-rules-modal__rule-summary" @click="toggleExpand(rule)">
              <span class="phase-rules-modal__drag-handle" title="Drag to reorder">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
                  <circle cx="9" cy="5" r="1.5"/><circle cx="15" cy="5" r="1.5"/>
                  <circle cx="9" cy="12" r="1.5"/><circle cx="15" cy="12" r="1.5"/>
                  <circle cx="9" cy="19" r="1.5"/><circle cx="15" cy="19" r="1.5"/>
                </svg>
              </span>
              <span class="phase-rules-modal__rule-order">{{ index + 1 }}.</span>
              <span class="phase-rules-modal__rule-type">{{ $t('phaseRules.requiredField') }}</span>
              <span class="phase-rules-modal__rule-field">{{ getFieldName(rule.field_id) }}</span>
              <span class="phase-rules-modal__rule-direction">
                {{ rule.direction === 'forward' ? $t('phaseRules.forward') : $t('phaseRules.any') }}
              </span>
            </div>

            <!-- Expanded inline edit (shown when expandedRuleId === rule.id) -->
            <div v-if="expandedRuleId === rule.id" class="phase-rules-modal__rule-edit">
              <div class="phase-rules-modal__edit-row">
                <label class="phase-rules-modal__edit-label">{{ $t('phaseRules.fieldLabel') }}</label>
                <select v-model="editFieldId" class="phase-rules-modal__edit-select">
                  <option v-for="f in editableFields(rule)" :key="f.id" :value="f.id">{{ f.name }}</option>
                </select>
              </div>
              <div class="phase-rules-modal__edit-row">
                <label class="phase-rules-modal__edit-label">{{ $t('phaseRules.directionLabel') }}</label>
                <select v-model="editDirection" class="phase-rules-modal__edit-select">
                  <option value="forward">{{ $t('phaseRules.forward') }}</option>
                  <option value="any">{{ $t('phaseRules.any') }}</option>
                </select>
              </div>
              <div class="phase-rules-modal__edit-actions">
                <button class="phase-rules-modal__edit-save" :disabled="savingRule" @click="saveEdit(rule)">
                  {{ savingRule ? $t('phaseRules.saving') : $t('phaseRules.save') }}
                </button>
              </div>
            </div>

            <!-- Actions row (always visible) -->
            <div class="phase-rules-modal__rule-actions">
              <label class="phase-rules-modal__toggle">
                <input
                  type="checkbox"
                  :checked="rule.is_active"
                  @change="toggleRuleActive(rule)"
                />
                <span>{{ rule.is_active ? $t('phaseRules.active') : $t('phaseRules.inactive') }}</span>
              </label>
              <button
                class="phase-rules-modal__delete-btn"
                :title="$t('phaseRules.deleteRule')"
                @click.stop="deleteRule(rule)"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="M3 6h18M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>
                </svg>
              </button>
            </div>
          </div>
        </div>

        <!-- Add rule form (inline, no nested modal) -->
        <div v-if="addingRule" class="phase-rules-modal__add-form">
          <div class="phase-rules-modal__add-row">
            <label class="phase-rules-modal__add-label">{{ $t('phaseRules.fieldLabel') }}</label>
            <select v-model="newRuleFieldId" class="phase-rules-modal__add-select">
              <option :value="null" disabled>{{ $t('phaseRules.selectField') }}</option>
              <option v-for="f in availableFields" :key="f.id" :value="f.id">{{ f.name }}</option>
            </select>
          </div>
          <div class="phase-rules-modal__add-row">
            <label class="phase-rules-modal__add-label">{{ $t('phaseRules.directionLabel') }}</label>
            <select v-model="newRuleDirection" class="phase-rules-modal__add-select">
              <option value="forward">{{ $t('phaseRules.forward') }}</option>
              <option value="any">{{ $t('phaseRules.any') }}</option>
            </select>
          </div>
          <div class="phase-rules-modal__add-actions">
            <button
              class="phase-rules-modal__add-confirm"
              :disabled="!newRuleFieldId || savingRule"
              @click="submitNewRule"
            >
              {{ savingRule ? $t('phaseRules.saving') : $t('phaseRules.addRule') }}
            </button>
            <button class="phase-rules-modal__add-cancel" @click="cancelAddRule">
              Cancel
            </button>
          </div>
        </div>
      </div>

      <!-- Footer -->
      <div class="phase-rules-modal__footer">
        <button
          v-if="!addingRule"
          class="phase-rules-modal__add-btn"
          @click="startAddRule"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
            <path d="M12 5v14M5 12h14"/>
          </svg>
          {{ $t('phaseRules.addRule') }}
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import PipeSettingsService from '@baserow/modules/pipe/services/pipeSettings'

export default {
  name: 'PhaseRulesModal',
  props: {
    phase: { type: Object, required: true },
    pipeId: { type: [Number, String], required: true },
  },
  emits: ['close'],
  data() {
    return {
      loading: true,
      rules: [],
      addingRule: false,
      newRuleFieldId: null,
      newRuleDirection: 'forward',
      savingRule: false,
      // Drag-to-reorder state (frontend-only — PhaseRule has no order field)
      dragIndex: null,
      dragOverIndex: null,
      // Click-to-expand inline edit state
      expandedRuleId: null,
      editFieldId: null,
      editDirection: 'forward',
    }
  },
  computed: {
    service() {
      return PipeSettingsService(this.$client)
    },
    pipeFields() {
      return this.$store.state['pipe/kanban'].fields || []
    },
    availableFields() {
      const usedFieldIds = this.rules.map((r) => r.field_id)
      return this.pipeFields.filter((f) => !usedFieldIds.includes(f.id))
    },
  },
  async mounted() {
    this.$el.focus()
    await this.fetchRules()
  },
  methods: {
    async fetchRules() {
      this.loading = true
      try {
        const { data } = await this.service.listPhaseRules({ phaseId: this.phase.id })
        this.rules = data
      } catch (e) {
        this.$store.dispatch('toast/error', {
          title: 'Load failed',
          message: e?.response?.data?.detail || 'Could not load phase rules',
        })
      } finally {
        this.loading = false
      }
    },
    getFieldName(fieldId) {
      const field = this.pipeFields.find((f) => f.id === fieldId)
      return field ? field.name : `Field #${fieldId}`
    },
    startAddRule() {
      this.addingRule = true
      this.newRuleFieldId = null
      this.newRuleDirection = 'forward'
    },
    cancelAddRule() {
      this.addingRule = false
    },
    async submitNewRule() {
      if (!this.newRuleFieldId || this.savingRule) return
      this.savingRule = true
      try {
        const { data } = await this.service.createPhaseRule({
          phaseId: this.phase.id,
          data: {
            type: 'required_field',
            field_id: this.newRuleFieldId,
            direction: this.newRuleDirection,
            is_active: true,
          },
        })
        this.rules.push(data)
        this.addingRule = false
      } catch (e) {
        this.$store.dispatch('toast/error', {
          title: 'Create failed',
          message: e?.response?.data?.detail || 'Could not create rule',
        })
      } finally {
        this.savingRule = false
      }
    },
    async toggleRuleActive(rule) {
      const newActive = !rule.is_active
      try {
        await this.service.updatePhaseRule({
          phaseId: this.phase.id,
          ruleId: rule.id,
          data: { is_active: newActive },
        })
        rule.is_active = newActive
      } catch (e) {
        this.$store.dispatch('toast/error', {
          title: 'Update failed',
          message: e?.response?.data?.detail || 'Could not update rule',
        })
      }
    },
    async deleteRule(rule) {
      try {
        await this.service.deletePhaseRule({
          phaseId: this.phase.id,
          ruleId: rule.id,
        })
        this.rules = this.rules.filter((r) => r.id !== rule.id)
        if (this.expandedRuleId === rule.id) this.expandedRuleId = null
      } catch (e) {
        this.$store.dispatch('toast/error', {
          title: 'Delete failed',
          message: e?.response?.data?.detail || 'Could not delete rule',
        })
      }
    },
    // --- Drag-to-reorder (frontend-only, no backend order field) ---
    onDragStart(index, event) {
      this.dragIndex = index
      event.dataTransfer.effectAllowed = 'move'
    },
    onDragOver(index) {
      this.dragOverIndex = index
    },
    onDrop(index) {
      if (this.dragIndex !== null && this.dragIndex !== index) {
        const moved = this.rules.splice(this.dragIndex, 1)[0]
        this.rules.splice(index, 0, moved)
      }
      this.dragIndex = null
      this.dragOverIndex = null
    },
    onDragEnd() {
      this.dragIndex = null
      this.dragOverIndex = null
    },
    // --- Click-to-expand inline editing ---
    toggleExpand(rule) {
      if (this.expandedRuleId === rule.id) {
        this.expandedRuleId = null
      } else {
        this.expandedRuleId = rule.id
        this.editFieldId = rule.field_id
        this.editDirection = rule.direction
      }
    },
    editableFields(rule) {
      // Include the rule's own field plus any unused fields
      const usedFieldIds = this.rules
        .filter((r) => r.id !== rule.id)
        .map((r) => r.field_id)
      return this.pipeFields.filter((f) => !usedFieldIds.includes(f.id))
    },
    async saveEdit(rule) {
      if (this.savingRule) return
      this.savingRule = true
      try {
        await this.service.updatePhaseRule({
          phaseId: this.phase.id,
          ruleId: rule.id,
          data: { field_id: this.editFieldId, direction: this.editDirection },
        })
        rule.field_id = this.editFieldId
        rule.direction = this.editDirection
        this.expandedRuleId = null
      } catch (e) {
        this.$store.dispatch('toast/error', {
          title: 'Update failed',
          message: e?.response?.data?.detail || 'Could not update rule',
        })
      } finally {
        this.savingRule = false
      }
    },
  },
}
</script>

<style scoped>
.phase-rules-modal {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
}

.phase-rules-modal__backdrop {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.3);
  backdrop-filter: blur(6px) saturate(1.2);
  animation: phaseRulesBackdropIn 0.3s ease;
}

@keyframes phaseRulesBackdropIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.phase-rules-modal__dialog {
  position: relative;
  z-index: 1;
  background: #ffffff;
  border-radius: 14px;
  box-shadow: 0 20px 60px rgba(15, 23, 42, 0.16), 0 4px 12px rgba(15, 23, 42, 0.06), 0 0 0 1px rgba(13, 148, 136, 0.06);
  width: 520px;
  max-width: calc(100vw - 32px);
  max-height: calc(100vh - 64px);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  animation: phaseRulesSlideIn 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes phaseRulesSlideIn {
  from {
    opacity: 0;
    transform: translateY(20px) scale(0.92);
    filter: blur(4px);
  }
  60% {
    opacity: 1;
    transform: translateY(-3px) scale(1.005);
    filter: blur(0);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
    filter: blur(0);
  }
}

.phase-rules-modal__header {
  padding: 24px 28px 16px;
  border-bottom: 1px solid #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.phase-rules-modal__title {
  font-size: 1.5rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0;
  line-height: 1.35;
  letter-spacing: -0.025em;
}

.phase-rules-modal__close-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  flex-shrink: 0;
  transition: background 0.15s, color 0.15s;
}

.phase-rules-modal__close-btn:hover {
  background: #f1f5f9;
  color: #334155;
}

.phase-rules-modal__body {
  padding: 20px 28px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  flex: 1;
}

.phase-rules-modal__loading {
  padding: 24px;
  text-align: center;
  color: #94a3b8;
  font-size: 1.3rem;
}

.phase-rules-modal__empty {
  padding: 28px 16px;
  text-align: center;
}

.phase-rules-modal__empty-title {
  font-size: 1.35rem;
  font-weight: 600;
  color: #334155;
  margin: 0 0 6px;
}

.phase-rules-modal__empty-hint {
  font-size: 1.2rem;
  color: #94a3b8;
  margin: 0;
  font-weight: 450;
  line-height: 1.5;
}

.phase-rules-modal__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.phase-rules-modal__rule-card {
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  background: #ffffff;
  transition: border-color 0.2s, background 0.2s, opacity 0.2s;
  cursor: default;
}

.phase-rules-modal__rule-card--inactive {
  opacity: 0.5;
}

.phase-rules-modal__rule-card--expanded {
  background: #f8fafc;
  border-color: #0d9488;
}

.phase-rules-modal__rule-card--drag-over {
  border-top: 2px solid #0d9488;
}

.phase-rules-modal__rule-summary {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 14px;
  cursor: pointer;
  user-select: none;
}

.phase-rules-modal__rule-summary:hover {
  background: #f8fafc;
  border-radius: 8px 8px 0 0;
}

.phase-rules-modal__drag-handle {
  cursor: grab;
  color: #94a3b8;
  line-height: 1;
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

.phase-rules-modal__drag-handle:active {
  cursor: grabbing;
}

.phase-rules-modal__rule-order {
  font-size: 1.1rem;
  font-weight: 700;
  color: #94a3b8;
  min-width: 18px;
}

.phase-rules-modal__rule-type {
  font-size: 1.15rem;
  font-weight: 600;
  color: #334155;
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 4px;
}

.phase-rules-modal__rule-field {
  font-size: 1.2rem;
  font-weight: 550;
  color: #0f172a;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.phase-rules-modal__rule-direction {
  font-size: 1.1rem;
  color: #64748b;
  font-weight: 450;
}

.phase-rules-modal__rule-edit {
  padding: 0 14px 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  animation: editExpand 0.2s ease;
}

@keyframes editExpand {
  from { opacity: 0; transform: translateY(-4px); }
  to { opacity: 1; transform: translateY(0); }
}

.phase-rules-modal__edit-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.phase-rules-modal__edit-label {
  font-size: 1.2rem;
  font-weight: 600;
  color: #475569;
  min-width: 70px;
}

.phase-rules-modal__edit-select {
  flex: 1;
  padding: 7px 10px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #0f172a;
  outline: none;
  background: #fff;
  cursor: pointer;
  font-family: inherit;
}

.phase-rules-modal__edit-select:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.12);
}

.phase-rules-modal__edit-actions {
  display: flex;
  justify-content: flex-end;
}

.phase-rules-modal__edit-save {
  padding: 7px 16px;
  background: #0d9488;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s;
}

.phase-rules-modal__edit-save:hover:not(:disabled) {
  background: #0f766e;
}

.phase-rules-modal__edit-save:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.phase-rules-modal__rule-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 14px;
  border-top: 1px solid #f1f5f9;
}

.phase-rules-modal__toggle {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 1.2rem;
  color: #475569;
  cursor: pointer;
  font-weight: 500;
  user-select: none;
}

.phase-rules-modal__toggle input[type="checkbox"] {
  width: 15px;
  height: 15px;
  cursor: pointer;
  accent-color: #0d9488;
}

.phase-rules-modal__delete-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}

.phase-rules-modal__delete-btn:hover {
  background: #fef2f2;
  color: #dc2626;
}

.phase-rules-modal__add-form {
  border: 1.5px solid #0d9488;
  border-radius: 10px;
  background: #f0fdfa;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  animation: editExpand 0.2s ease;
}

.phase-rules-modal__add-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.phase-rules-modal__add-label {
  font-size: 1.2rem;
  font-weight: 600;
  color: #475569;
  min-width: 70px;
}

.phase-rules-modal__add-select {
  flex: 1;
  padding: 7px 10px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #0f172a;
  outline: none;
  background: #fff;
  cursor: pointer;
  font-family: inherit;
}

.phase-rules-modal__add-select:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.12);
}

.phase-rules-modal__add-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.phase-rules-modal__add-confirm {
  padding: 8px 18px;
  background: #0d9488;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s;
}

.phase-rules-modal__add-confirm:hover:not(:disabled) {
  background: #0f766e;
}

.phase-rules-modal__add-confirm:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.phase-rules-modal__add-cancel {
  padding: 8px 18px;
  background: transparent;
  color: #475569;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: 500;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s;
}

.phase-rules-modal__add-cancel:hover {
  background: #f1f5f9;
}

.phase-rules-modal__footer {
  padding: 14px 28px 24px;
  border-top: 1px solid #f1f5f9;
  display: flex;
  align-items: center;
}

.phase-rules-modal__add-btn {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 8px 16px;
  background: #0d9488;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 1.25rem;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s, transform 0.15s;
}

.phase-rules-modal__add-btn:hover {
  background: #0f766e;
  transform: translateY(-1px);
}

.phase-rules-modal__add-btn:active {
  transform: translateY(0);
}
</style>
