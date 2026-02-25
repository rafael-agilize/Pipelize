<template>
  <div class="connector-field-edit">
    <span v-if="value && value.length > 0">
      {{ value.length }} linked record{{ value.length === 1 ? '' : 's' }}
    </span>
    <span v-else class="connector-field-edit__empty">No links</span>
  </div>
</template>

<script>
/**
 * ConnectorRowEditField — Phase 1 skeleton row edit component for connector fields.
 *
 * Shows count of linked records.
 * Full UI (link browser, add/remove links) is deferred to Phase 2+.
 */
export default {
  name: 'ConnectorRowEditField',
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
  emits: ['update'],
}
</script>
