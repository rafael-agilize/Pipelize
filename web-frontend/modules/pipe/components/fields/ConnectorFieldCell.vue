<template>
  <div class="field-cell__value">
    <span v-if="value && value.length > 0">
      {{ value.length }} link{{ value.length === 1 ? '' : 's' }}
    </span>
    <span v-else class="field-cell__empty"></span>
  </div>
</template>

<script>
/**
 * ConnectorFieldCell — Phase 1 skeleton grid cell component.
 *
 * Displays a count of linked records.
 * Full UI (link browser, search, display linked row data) is deferred to Phase 2+.
 */
export default {
  name: 'ConnectorFieldCell',
  props: {
    field: {
      type: Object,
      required: true,
    },
    value: {
      type: Array,
      default: () => [],
    },
  },
}
</script>
