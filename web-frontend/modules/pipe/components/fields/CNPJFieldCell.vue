<template>
  <div class="field-cell__value">
    <span v-if="value">{{ formatCNPJ(value) }}</span>
    <span v-else class="field-cell__empty"></span>
  </div>
</template>

<script>
/**
 * CNPJFieldCell — Phase 1 skeleton grid cell component.
 *
 * Renders raw CNPJ value in formatted display ("00.000.000/0000-00").
 * Full UX (auto-format on blur, inline validation errors) is deferred to Phase 2+.
 */
export default {
  name: 'CNPJFieldCell',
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
    formatCNPJ(value) {
      if (!value) return ''
      const digits = value.replace(/\D/g, '')
      if (digits.length === 14) {
        return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5, 8)}/${digits.slice(8, 12)}-${digits.slice(12, 14)}`
      }
      return value
    },
  },
}
</script>
