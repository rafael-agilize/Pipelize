<template>
  <span
    v-if="status"
    class="sla-badge"
    :class="`sla-badge--${status}`"
    :title="statusLabel"
  ></span>
</template>

<script>
export default {
  name: 'SLABadge',
  props: {
    status: {
      type: String,
      default: null,
      validator: (v) => v === null || ['on_track', 'late', 'expired'].includes(v),
    },
  },
  computed: {
    statusLabel() {
      const labels = {
        on_track: 'On track',
        late: 'Late',
        expired: 'Expired',
      }
      return labels[this.status] || ''
    },
  },
}
</script>

<style scoped>
.sla-badge {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.sla-badge--on_track {
  background-color: var(--color-success-500, #2da562);
}

.sla-badge--late {
  background-color: var(--color-warning-500, #e8a820);
}

.sla-badge--expired {
  background-color: var(--color-error-500, #d0342c);
}
</style>
