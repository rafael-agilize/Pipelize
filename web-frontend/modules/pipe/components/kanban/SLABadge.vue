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
      // Backend uses 'on_time' (not 'on_track') — accept both for forward compat
      validator: (v) =>
        v === null || ['on_time', 'on_track', 'approaching', 'late', 'expired'].includes(v),
    },
  },
  computed: {
    statusLabel() {
      const labels = {
        on_time: 'On time',
        on_track: 'On track',
        approaching: 'Approaching deadline',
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
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex-shrink: 0;
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.8);
}

.sla-badge--on_track,
.sla-badge--on_time {
  background-color: #10b981;
}

.sla-badge--approaching {
  background-color: #fbbf24;
}

.sla-badge--late {
  background-color: #f59e0b;
}

.sla-badge--expired {
  background-color: #ef4444;
}
</style>
