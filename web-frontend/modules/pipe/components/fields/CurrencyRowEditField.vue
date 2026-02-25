<template>
  <FormGroup :error="touched && !valid">
    <FormInput
      ref="input"
      v-model="copy"
      size="large"
      :error="touched && !valid"
      :disabled="readOnly"
      :placeholder="currencyPlaceholder"
      @keyup.enter="$refs.input.blur()"
      @focus="select()"
      @blur="unselect()"
    />
    <template #error>
      <span v-show="touched && !valid">
        {{ error }}
      </span>
    </template>
  </FormGroup>
</template>

<script>
import rowEditField from '@baserow/modules/database/mixins/rowEditField'
import rowEditFieldInput from '@baserow/modules/database/mixins/rowEditFieldInput'

export default {
  name: 'CurrencyRowEditField',
  mixins: [rowEditField, rowEditFieldInput],
  computed: {
    currencyPlaceholder() {
      const currency = this.field.currency || 'USD'
      const prefixes = { BRL: 'R$ 0,00', USD: '$0.00', EUR: '€0,00' }
      return prefixes[currency] || '$0.00'
    },
  },
}
</script>
