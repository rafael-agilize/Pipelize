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
    return { name: '', fieldType: 'text' }
  },
  mounted() {
    this.$nextTick(() => { this.$refs.nameInput?.focus() })
  },
  methods: {
    save() {
      if (!this.name.trim()) return
      this.$emit('save', { name: this.name.trim(), fieldType: this.fieldType, options: {} })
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
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  background: #f8fafc;
}

.add-field-inline__row {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.add-field-inline__name {
  flex: 1;
  padding: 7px 10px;
  font-size: 1.2rem;
  border: 1.5px solid #e2e8f0;
  border-radius: 6px;
  outline: none;
  font-family: inherit;
  color: #0f172a;
}

.add-field-inline__name:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.add-field-inline__type {
  padding: 7px 10px;
  font-size: 1.2rem;
  border: 1.5px solid #e2e8f0;
  border-radius: 6px;
  background: #fff;
  font-family: inherit;
  color: #334155;
}

.add-field-inline__actions {
  display: flex;
  gap: 6px;
}

.add-field-inline__save {
  padding: 6px 14px;
  font-size: 1.15rem;
  font-weight: 600;
  background: #0d9488;
  color: #fff;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}

.add-field-inline__save:hover:not(:disabled) {
  background: #0f766e;
}

.add-field-inline__save:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.add-field-inline__cancel {
  padding: 6px 14px;
  font-size: 1.15rem;
  background: none;
  color: #64748b;
  border: 1.5px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}

.add-field-inline__cancel:hover {
  background: #f1f5f9;
}
</style>
