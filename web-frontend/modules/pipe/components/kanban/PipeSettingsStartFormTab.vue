<template>
  <div class="start-form-tab">
    <div v-if="loading" class="start-form-tab__loading">
      {{ $t('pipeSettings.loading') }}
    </div>
    <template v-else>
      <!-- Saved indicator -->
      <div v-if="showSaved" class="start-form-tab__saved-indicator">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
          <path d="M20 6 9 17l-5-5"/>
        </svg>
        {{ $t('pipeSettings.saved') }}
      </div>

      <div class="start-form-tab__section">
        <h4 class="start-form-tab__section-title">{{ $t('startFormTab.title') }}</h4>
        <p class="start-form-tab__section-subtitle">{{ $t('startFormTab.subtitle') }}</p>
      </div>

      <!-- Form metadata -->
      <div class="start-form-tab__meta">
        <div class="start-form-tab__meta-field">
          <label class="start-form-tab__label">{{ $t('startFormTab.formTitle') }}</label>
          <input
            v-model="formTitle"
            type="text"
            class="start-form-tab__input"
            @input="debouncedSave"
          />
        </div>
        <div class="start-form-tab__meta-field">
          <label class="start-form-tab__label">{{ $t('startFormTab.formDescription') }}</label>
          <textarea
            v-model="formDescription"
            class="start-form-tab__textarea"
            rows="2"
            @input="debouncedSave"
          ></textarea>
        </div>
        <div class="start-form-tab__meta-field start-form-tab__meta-field--inline">
          <input
            id="publicToggle"
            v-model="isPublic"
            type="checkbox"
            class="start-form-tab__checkbox"
            @change="debouncedSave"
          />
          <label for="publicToggle" class="start-form-tab__label start-form-tab__label--inline">
            {{ $t('startFormTab.publicToggle') }}
            <span class="start-form-tab__hint">{{ $t('startFormTab.publicHint') }}</span>
          </label>
        </div>
      </div>

      <!-- Two-column field picker -->
      <div class="start-form-tab__columns">
        <!-- Left: available fields -->
        <div class="start-form-tab__column">
          <div class="start-form-tab__column-header">{{ $t('startFormTab.availableFields') }}</div>
          <div
            class="start-form-tab__field-list"
            @dragover.prevent
            @drop="onDropToAvailable"
          >
            <div
              v-if="availableFields.length === 0"
              class="start-form-tab__empty"
            >
              {{ $t('startFormTab.noFieldsAvailable') }}
            </div>
            <div
              v-for="field in availableFields"
              :key="field.id"
              class="start-form-tab__field-item start-form-tab__field-item--available"
              draggable="true"
              @dragstart="onDragStartAvailable($event, field)"
            >
              <span class="start-form-tab__field-name">{{ field.name }}</span>
              <span class="start-form-tab__field-type">{{ field.type }}</span>
              <button
                class="start-form-tab__add-field-btn"
                @click="addField(field)"
              >+</button>
            </div>
          </div>
        </div>

        <!-- Right: selected fields (ordered) -->
        <div class="start-form-tab__column">
          <div class="start-form-tab__column-header">{{ $t('startFormTab.selectedFields') }}</div>
          <div
            class="start-form-tab__field-list"
            @dragover.prevent="onDragOverSelected"
            @drop="onDropToSelected"
          >
            <div
              v-if="selectedFields.length === 0"
              class="start-form-tab__empty"
            >
              {{ $t('startFormTab.noFieldsSelected') }}
            </div>
            <div
              v-for="(field, idx) in selectedFields"
              :key="field.field_id"
              class="start-form-tab__field-item start-form-tab__field-item--selected"
              :class="{ 'start-form-tab__field-item--drag-over': dragOverIndex === idx }"
              draggable="true"
              @dragstart="onDragStartSelected($event, idx)"
              @dragover.prevent="onDragOverItem($event, idx)"
              @dragleave="onDragLeaveItem"
              @drop.prevent="onDropOnItem($event, idx)"
            >
              <span class="start-form-tab__drag-handle">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <circle cx="9" cy="5" r="1" fill="currentColor"/><circle cx="9" cy="12" r="1" fill="currentColor"/><circle cx="9" cy="19" r="1" fill="currentColor"/>
                  <circle cx="15" cy="5" r="1" fill="currentColor"/><circle cx="15" cy="12" r="1" fill="currentColor"/><circle cx="15" cy="19" r="1" fill="currentColor"/>
                </svg>
              </span>
              <span class="start-form-tab__field-name">{{ field.name }}</span>
              <label class="start-form-tab__required-label">
                <input
                  type="checkbox"
                  :checked="field.required"
                  class="start-form-tab__checkbox start-form-tab__checkbox--small"
                  @change="toggleRequired(idx)"
                />
                {{ $t('startFormTab.required') }}
              </label>
              <button
                class="start-form-tab__remove-field-btn"
                @click="removeField(idx)"
              >
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
                  <path d="M18 6 6 18M6 6l12 12"/>
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>

      <div v-if="saveError" class="start-form-tab__error">
        {{ $t('pipeSettings.saveError') }}
      </div>
    </template>
  </div>
</template>

<script>
import debounce from 'lodash/debounce'
import PipeSettingsService from '@baserow/modules/pipe/services/pipeSettings'

export default {
  name: 'PipeSettingsStartFormTab',

  props: {
    pipeId: {
      type: [Number, String],
      required: true,
    },
  },

  data() {
    return {
      loading: true,
      saving: false,
      savedAt: 0,
      saveError: false,
      formTitle: '',
      formDescription: '',
      isPublic: false,
      token: '',
      // selectedFields: [{field_id, help_text, required, name, type}] — order matters
      selectedFields: [],
      dragIndex: null,
      dragOverIndex: null,
      dragSource: null, // 'available' or 'selected'
      dragField: null,
    }
  },

  computed: {
    showSaved() {
      return Date.now() - this.savedAt < 2000
    },

    allFields() {
      return this.$store.state['pipe/kanban']?.fields || []
    },

    availableFields() {
      const selectedIds = new Set(this.selectedFields.map((f) => f.field_id))
      return this.allFields.filter((f) => !selectedIds.has(f.id))
    },
  },

  async mounted() {
    try {
      const { data } = await PipeSettingsService(this.$client).getStartFormConfig({
        pipeId: this.pipeId,
      })
      this.formTitle = data.title || ''
      this.formDescription = data.description || ''
      this.isPublic = data.public || false
      this.token = data.token || ''

      // Build selectedFields preserving field_options array order (Pitfall 4 — keep as ordered array)
      const fieldMap = {}
      for (const f of this.allFields) {
        fieldMap[f.id] = f
      }
      this.selectedFields = (data.field_options || [])
        .filter((opt) => fieldMap[opt.field_id])
        .map((opt) => ({
          field_id: opt.field_id,
          help_text: opt.help_text || '',
          required: opt.required || false,
          name: fieldMap[opt.field_id]?.name || `Field ${opt.field_id}`,
          type: fieldMap[opt.field_id]?.type || 'text',
        }))
    } catch (_) {
      // Use defaults if fetch fails
    } finally {
      this.loading = false
    }
  },

  created() {
    this.debouncedSave = debounce(this.save, 600)
  },

  beforeDestroy() {
    if (this.debouncedSave) {
      this.debouncedSave.cancel()
    }
  },

  methods: {
    addField(field) {
      this.selectedFields = [
        ...this.selectedFields,
        {
          field_id: field.id,
          help_text: '',
          required: false,
          name: field.name,
          type: field.type,
        },
      ]
      this.debouncedSave()
    },

    removeField(idx) {
      this.selectedFields = this.selectedFields.filter((_, i) => i !== idx)
      this.debouncedSave()
    },

    toggleRequired(idx) {
      const updated = [...this.selectedFields]
      updated[idx] = { ...updated[idx], required: !updated[idx].required }
      this.selectedFields = updated
      this.debouncedSave()
    },

    // Drag from available list
    onDragStartAvailable(event, field) {
      this.dragSource = 'available'
      this.dragField = field
      event.dataTransfer.setData('text/plain', String(field.id))
      event.dataTransfer.effectAllowed = 'copy'
    },

    // Drag from selected list (for reorder)
    onDragStartSelected(event, idx) {
      this.dragSource = 'selected'
      this.dragIndex = idx
      event.dataTransfer.setData('text/plain', String(idx))
      event.dataTransfer.effectAllowed = 'move'
    },

    onDragOverSelected(event) {
      event.preventDefault()
    },

    onDragOverItem(event, idx) {
      event.preventDefault()
      if (this.dragSource === 'selected') {
        this.dragOverIndex = idx
      }
    },

    onDragLeaveItem() {
      this.dragOverIndex = null
    },

    onDropToAvailable(event) {
      event.preventDefault()
      // Drop from selected to available = remove field
      if (this.dragSource === 'selected' && this.dragIndex != null) {
        this.removeField(this.dragIndex)
      }
      this.dragSource = null
      this.dragIndex = null
      this.dragOverIndex = null
    },

    onDropToSelected(event) {
      event.preventDefault()
      if (this.dragSource === 'available' && this.dragField) {
        this.addField(this.dragField)
      }
      this.dragSource = null
      this.dragField = null
      this.dragOverIndex = null
    },

    onDropOnItem(event, toIdx) {
      event.preventDefault()
      if (this.dragSource === 'selected' && this.dragIndex != null && this.dragIndex !== toIdx) {
        const updated = [...this.selectedFields]
        const [moved] = updated.splice(this.dragIndex, 1)
        updated.splice(toIdx, 0, moved)
        this.selectedFields = updated
        this.debouncedSave()
      } else if (this.dragSource === 'available' && this.dragField) {
        const newField = {
          field_id: this.dragField.id,
          help_text: '',
          required: false,
          name: this.dragField.name,
          type: this.dragField.type,
        }
        const updated = [...this.selectedFields]
        updated.splice(toIdx, 0, newField)
        this.selectedFields = updated
        this.debouncedSave()
      }
      this.dragSource = null
      this.dragIndex = null
      this.dragField = null
      this.dragOverIndex = null
    },

    async save() {
      if (this.saving) return
      this.saving = true
      this.saveError = false
      try {
        // field_options MUST stay as an ordered array — never convert to object (Pitfall 4)
        const fieldOptions = this.selectedFields.map((f) => ({
          field_id: f.field_id,
          help_text: f.help_text || '',
          required: f.required || false,
        }))
        await PipeSettingsService(this.$client).updateStartFormConfig({
          pipeId: this.pipeId,
          data: {
            title: this.formTitle,
            description: this.formDescription,
            field_options: fieldOptions,
            public: this.isPublic,
          },
        })
        this.savedAt = Date.now()
        setTimeout(() => {
          this.$forceUpdate()
        }, 2100)
      } catch (_) {
        this.saveError = true
        this.$store.dispatch('toast/error', {
          title: this.$t('pipeSettings.saveError'),
          message: '',
        })
      } finally {
        this.saving = false
      }
    },
  },
}
</script>

<style scoped>
.start-form-tab {
  padding: 20px 24px;
  position: relative;
}

.start-form-tab__loading {
  padding: 32px;
  text-align: center;
  color: #94a3b8;
  font-size: 1.3rem;
}

.start-form-tab__saved-indicator {
  position: absolute;
  top: 16px;
  right: 24px;
  display: flex;
  align-items: center;
  gap: 5px;
  color: #10b981;
  font-size: 1.2rem;
  font-weight: 500;
  animation: savedFadeIn 0.3s ease;
}

@keyframes savedFadeIn {
  from { opacity: 0; transform: translateY(-4px); }
  to { opacity: 1; transform: translateY(0); }
}

.start-form-tab__section {
  margin-bottom: 16px;
}

.start-form-tab__section-title {
  font-size: 1.4rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0 0 4px;
  letter-spacing: -0.02em;
}

.start-form-tab__section-subtitle {
  font-size: 1.2rem;
  color: #64748b;
  margin: 0;
  font-weight: 450;
}

.start-form-tab__meta {
  margin-bottom: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.start-form-tab__meta-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.start-form-tab__meta-field--inline {
  flex-direction: row;
  align-items: center;
  gap: 10px;
}

.start-form-tab__label {
  font-size: 1.25rem;
  font-weight: 600;
  color: #334155;
}

.start-form-tab__label--inline {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  font-weight: 500;
}

.start-form-tab__hint {
  font-size: 1.1rem;
  color: #94a3b8;
  font-weight: 450;
}

.start-form-tab__input {
  padding: 8px 12px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  transition: border-color 0.2s;
  font-family: inherit;
}

.start-form-tab__input:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.start-form-tab__textarea {
  padding: 8px 12px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  transition: border-color 0.2s;
  font-family: inherit;
  resize: vertical;
  min-height: 56px;
}

.start-form-tab__textarea:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.start-form-tab__checkbox {
  width: 16px;
  height: 16px;
  cursor: pointer;
  accent-color: #0d9488;
  flex-shrink: 0;
}

.start-form-tab__checkbox--small {
  width: 14px;
  height: 14px;
}

/* Two-column layout */
.start-form-tab__columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.start-form-tab__column {
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
}

.start-form-tab__column-header {
  padding: 10px 14px;
  font-size: 1.2rem;
  font-weight: 600;
  color: #64748b;
  background: #f8fafc;
  border-bottom: 1.5px solid #e2e8f0;
}

.start-form-tab__field-list {
  min-height: 120px;
  padding: 8px;
}

.start-form-tab__empty {
  font-size: 1.15rem;
  color: #94a3b8;
  font-weight: 450;
  font-style: italic;
  padding: 12px 8px;
  text-align: center;
}

.start-form-tab__field-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  margin-bottom: 4px;
  cursor: grab;
  transition: background 0.15s;
  border: 1.5px solid transparent;
}

.start-form-tab__field-item--available {
  background: #f8fafc;
  border-color: #e2e8f0;
}

.start-form-tab__field-item--available:hover {
  background: #f1f5f9;
  border-color: #cbd5e1;
}

.start-form-tab__field-item--selected {
  background: #f0fdf4;
  border-color: #bbf7d0;
}

.start-form-tab__field-item--selected:hover {
  background: #dcfce7;
}

.start-form-tab__field-item--drag-over {
  border-color: #0d9488 !important;
  background: #f0fdfa !important;
}

.start-form-tab__drag-handle {
  color: #cbd5e1;
  cursor: grab;
  flex-shrink: 0;
}

.start-form-tab__field-name {
  flex: 1;
  font-size: 1.2rem;
  font-weight: 500;
  color: #334155;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.start-form-tab__field-type {
  font-size: 1.1rem;
  color: #94a3b8;
  font-weight: 450;
  background: #f1f5f9;
  padding: 1px 6px;
  border-radius: 4px;
  flex-shrink: 0;
}

.start-form-tab__add-field-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  padding: 0;
  border: none;
  border-radius: 5px;
  background: #0d9488;
  color: #ffffff;
  font-size: 1.4rem;
  line-height: 1;
  cursor: pointer;
  flex-shrink: 0;
  transition: background 0.15s;
}

.start-form-tab__add-field-btn:hover {
  background: #0f766e;
}

.start-form-tab__required-label {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 1.1rem;
  color: #64748b;
  font-weight: 450;
  cursor: pointer;
  flex-shrink: 0;
  white-space: nowrap;
}

.start-form-tab__remove-field-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  padding: 0;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  flex-shrink: 0;
  transition: background 0.15s, color 0.15s;
}

.start-form-tab__remove-field-btn:hover {
  background: #fef2f2;
  color: #ef4444;
}

.start-form-tab__error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  padding: 10px 14px;
  font-size: 1.2rem;
  color: #991b1b;
  margin-top: 12px;
}
</style>
