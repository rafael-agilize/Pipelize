<template>
  <div class="grid-view__cell active">
    <div class="grid-field-text">
      {{ displayValue }}
    </div>
  </div>
</template>

<script>
import gridField from '@baserow/modules/database/mixins/gridField'

export default {
  name: 'AssigneeSelectFieldCell',
  mixins: [gridField],
  computed: {
    displayValue() {
      // Phase 1: display raw user_id. Full UI (name, avatar) comes in a later phase.
      if (this.value === null || this.value === undefined) {
        return ''
      }
      return `User #${this.value}`
    },
  },
}
</script>
