<template>
  <div
    ref="cell"
    class="grid-view__cell active"
    :class="{ editing: editing }"
    @contextmenu="stopContextIfEditing($event)"
  >
    <div v-if="!editing" class="grid-field-text">{{ formattedValue }}</div>
    <input
      v-else
      ref="input"
      v-model="copy"
      type="text"
      class="grid-field-text__input"
    />
  </div>
</template>

<script>
import gridField from '@baserow/modules/database/mixins/gridField'
import gridFieldInput from '@baserow/modules/database/mixins/gridFieldInput'

const CURRENCY_FORMAT = {
  BRL: { prefix: 'R$\u00a0', thousands: '.', decimal: ',' },
  USD: { prefix: '$', thousands: ',', decimal: '.' },
  EUR: { prefix: '\u20ac', thousands: '.', decimal: ',' },
}

export default {
  name: 'CurrencyFieldCell',
  mixins: [gridField, gridFieldInput],
  computed: {
    formattedValue() {
      if (this.value === null || this.value === undefined || this.value === '') {
        return ''
      }
      const currency = this.field.currency || 'USD'
      const fmt = CURRENCY_FORMAT[currency] || CURRENCY_FORMAT.USD
      const num = parseFloat(this.value)
      if (isNaN(num)) return String(this.value)

      const fixed = Math.abs(num).toFixed(2)
      const [intPart, decPart] = fixed.split('.')
      const formattedInt = intPart.replace(
        /\B(?=(\d{3})+(?!\d))/g,
        fmt.thousands
      )
      const sign = num < 0 ? '-' : ''
      return `${sign}${fmt.prefix}${formattedInt}${fmt.decimal}${decPart}`
    },
  },
  methods: {
    afterEdit() {
      this.$nextTick(() => {
        this.$refs.input.focus()
        this.$refs.input.selectionStart = this.$refs.input.selectionEnd = 100000
      })
    },
  },
}
</script>
