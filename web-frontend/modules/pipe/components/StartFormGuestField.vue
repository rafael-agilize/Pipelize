<template>
  <div class="start-form-field">
    <label class="start-form-field__label">
      {{ field.field_name || field.field_id }}
      <span v-if="field.required" class="start-form-field__required">*</span>
    </label>
    <p v-if="field.help_text" class="start-form-field__help">{{ field.help_text }}</p>

    <!-- long_text -->
    <textarea
      v-if="field.field_type === 'long_text'"
      :value="value"
      :class="['start-form-field__input', 'start-form-field__textarea', { 'start-form-field__input--error': error }]"
      rows="4"
      @input="$emit('update:value', $event.target.value)"
    ></textarea>

    <!-- boolean / checkbox -->
    <label
      v-else-if="field.field_type === 'boolean'"
      class="start-form-field__checkbox-label"
    >
      <input
        type="checkbox"
        :checked="!!value"
        class="start-form-field__checkbox"
        @change="$emit('update:value', $event.target.checked)"
      />
      <span class="start-form-field__checkbox-text">{{ field.field_name || field.field_id }}</span>
    </label>

    <!-- single_select -->
    <select
      v-else-if="field.field_type === 'single_select'"
      :value="value"
      :class="['start-form-field__input', 'start-form-field__select', { 'start-form-field__input--error': error }]"
      @change="$emit('update:value', $event.target.value)"
    >
      <option value="">-- Select --</option>
      <option
        v-for="option in (field.select_options || [])"
        :key="option.id || option.value"
        :value="option.id || option.value"
      >
        {{ option.value || option.label }}
      </option>
    </select>

    <!-- assignee_select — not available for guests -->
    <div
      v-else-if="field.field_type === 'assignee_select'"
      class="start-form-field__unavailable"
    >
      Assignee selection is not available on public forms.
    </div>

    <!-- connector — skip for intake forms -->
    <div
      v-else-if="field.field_type === 'connector'"
      class="start-form-field__unavailable"
    >
      Connector fields are not available on public forms.
    </div>

    <!-- number / currency -->
    <input
      v-else-if="field.field_type === 'number' || field.field_type === 'currency'"
      type="number"
      :value="value"
      :class="['start-form-field__input', { 'start-form-field__input--error': error }]"
      step="any"
      @input="$emit('update:value', $event.target.value)"
    />

    <!-- date -->
    <input
      v-else-if="field.field_type === 'date'"
      type="date"
      :value="value"
      :class="['start-form-field__input', { 'start-form-field__input--error': error }]"
      @input="$emit('update:value', $event.target.value)"
    />

    <!-- cpf / cnpj — text with placeholder -->
    <input
      v-else-if="field.field_type === 'cpf'"
      type="text"
      :value="value"
      placeholder="000.000.000-00"
      :class="['start-form-field__input', { 'start-form-field__input--error': error }]"
      @input="$emit('update:value', $event.target.value)"
    />

    <input
      v-else-if="field.field_type === 'cnpj'"
      type="text"
      :value="value"
      placeholder="00.000.000/0000-00"
      :class="['start-form-field__input', { 'start-form-field__input--error': error }]"
      @input="$emit('update:value', $event.target.value)"
    />

    <!-- default: text input for all other types -->
    <input
      v-else
      type="text"
      :value="value"
      :class="['start-form-field__input', { 'start-form-field__input--error': error }]"
      @input="$emit('update:value', $event.target.value)"
    />

    <p v-if="error" class="start-form-field__error-msg">{{ error }}</p>
  </div>
</template>

<script setup>
defineProps({
  field: {
    type: Object,
    required: true,
  },
  value: {
    type: [String, Number, Boolean],
    default: '',
  },
  error: {
    type: String,
    default: null,
  },
})

defineEmits(['update:value'])
</script>

<style scoped>
.start-form-field {
  margin-bottom: 24px;
}

.start-form-field__label {
  display: block;
  font-weight: 600;
  margin-bottom: 6px;
  color: var(--color-neutral-900, #111827);
  font-size: 0.9rem;
}

.start-form-field__required {
  color: var(--color-error-500, #ef4444);
  margin-left: 2px;
}

.start-form-field__help {
  font-size: 0.8rem;
  color: var(--color-neutral-500, #6b7280);
  margin: 0 0 6px;
}

.start-form-field__input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 4px;
  font-size: 0.9rem;
  box-sizing: border-box;
  background: #fff;
  transition: border-color 0.15s;
}

.start-form-field__input:focus {
  outline: none;
  border-color: var(--color-primary-500, #4f46e5);
}

.start-form-field__input--error {
  border-color: var(--color-error-500, #ef4444);
}

.start-form-field__textarea {
  resize: vertical;
  min-height: 96px;
}

.start-form-field__select {
  appearance: auto;
}

.start-form-field__checkbox-label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-size: 0.9rem;
}

.start-form-field__checkbox {
  width: 16px;
  height: 16px;
}

.start-form-field__unavailable {
  color: var(--color-neutral-400, #9ca3af);
  font-size: 0.85rem;
  font-style: italic;
}

.start-form-field__error-msg {
  color: var(--color-error-500, #ef4444);
  font-size: 0.8rem;
  margin: 4px 0 0;
}
</style>
