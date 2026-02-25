<template>
  <div class="field-cell__value">
    <span v-if="value">{{ formatCPF(value) }}</span>
    <span v-else class="field-cell__empty"></span>
  </div>
</template>

<script>
/**
 * CPFFieldCell — Phase 1 skeleton grid cell component.
 *
 * Renders raw CPF value in formatted display ("000.000.000-00").
 * Full UX (auto-format on blur, inline validation errors) is deferred to Phase 2+.
 */
export default {
  name: 'CPFFieldCell',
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
  methods: {
    formatCPF(value) {
      if (!value) return ''
      const digits = value.replace(/\D/g, '')
      if (digits.length === 11) {
        return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6, 9)}-${digits.slice(9, 11)}`
      }
      return value
    },
  },
}
</script>
