<template>
  <input
    ref="input"
    v-model="copyValue"
    class="input"
    type="text"
    placeholder="00.000.000/0000-00"
    maxlength="18"
    @change="$emit('update', copyValue)"
    @keyup.enter="$emit('update', copyValue)"
  />
</template>

<script>
/**
 * CNPJRowEditField — Phase 1 skeleton row edit input for CNPJ fields.
 *
 * Renders a plain text input for CNPJ entry.
 * Full UX (auto-format on blur, inline validation errors) is deferred to Phase 2+.
 */
export default {
  name: 'CNPJRowEditField',
  props: {
    field: {
      type: Object,
      required: true,
    },
    value: {
      type: String,
      default: null,
    },
  },
  emits: ['update'],
  data() {
    return {
      copyValue: this.value || '',
    }
  },
  watch: {
    value(newValue) {
      this.copyValue = newValue || ''
    },
  },
  methods: {
    focus() {
      this.$refs.input.focus()
    },
  },
}
</script>
