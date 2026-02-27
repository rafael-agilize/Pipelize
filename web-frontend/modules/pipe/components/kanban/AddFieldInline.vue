<template>
  <div class="add-field-inline">
    <div class="add-field-inline__row">
      <input
        ref="nameInput"
        v-model="name"
        class="add-field-inline__name"
        :placeholder="$t('detail.fieldNamePlaceholder')"
        @keydown.enter="save"
        @keydown.esc="$emit('cancel')"
      />
      <select v-model="fieldType" class="add-field-inline__type">
        <option value="text">{{ $t('fieldTypes.text') }}</option>
        <option value="number">{{ $t('fieldTypes.number') }}</option>
        <option value="currency">{{ $t('fieldTypes.currency') }}</option>
        <option value="date">{{ $t('fieldTypes.date') }}</option>
        <option value="select">{{ $t('fieldTypes.select') }}</option>
        <option value="email">{{ $t('fieldTypes.email') }}</option>
        <option value="url">{{ $t('fieldTypes.url') }}</option>
        <option value="phone">{{ $t('fieldTypes.phone') }}</option>
        <option value="cpf">{{ $t('fieldTypes.cpf') }}</option>
        <option value="cnpj">{{ $t('fieldTypes.cnpj') }}</option>
        <option value="assignee">{{ $t('fieldTypes.assignee') }}</option>
      </select>
    </div>
    <div class="add-field-inline__actions">
      <button
        class="add-field-inline__save"
        :disabled="!name.trim()"
        @click="save"
      >
        {{ $t('detail.saveField') }}
      </button>
      <button class="add-field-inline__cancel" @click="$emit('cancel')">
        {{ $t('detail.cancel') }}
      </button>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AddFieldInline',

  emits: ['save', 'cancel'],

  data() {
    return {
      name: '',
      fieldType: 'text',
    }
  },

  mounted() {
    this.$nextTick(() => {
      this.$refs.nameInput?.focus()
    })
  },

  methods: {
    save() {
      if (!this.name.trim()) return
      this.$emit('save', {
        name: this.name.trim(),
        fieldType: this.fieldType,
        options: {},
      })
      this.name = ''
      this.fieldType = 'text'
    },
  },
}
</script>

<style scoped>
.add-field-inline {
  margin-top: 8px;
  padding: 10px;
  border: 1px solid var(--color-neutral-200, #e5e7eb);
  border-radius: 6px;
  background: var(--color-neutral-50, #f9fafb);
}

.add-field-inline__row {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.add-field-inline__name {
  flex: 1;
  padding: 6px 8px;
  font-size: 1.25rem;
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 4px;
  outline: none;
  font-family: inherit;
}

.add-field-inline__name:focus {
  border-color: var(--color-primary-400, #818cf8);
}

.add-field-inline__type {
  padding: 6px 8px;
  font-size: 1.25rem;
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 4px;
  background: #fff;
  font-family: inherit;
}

.add-field-inline__actions {
  display: flex;
  gap: 6px;
}

.add-field-inline__save {
  padding: 5px 12px;
  font-size: 1.15rem;
  background: var(--color-primary-600, #4f46e5);
  color: #fff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.add-field-inline__save:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.add-field-inline__cancel {
  padding: 5px 12px;
  font-size: 1.15rem;
  background: none;
  color: var(--color-neutral-600, #4b5563);
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 4px;
  cursor: pointer;
}
</style>
