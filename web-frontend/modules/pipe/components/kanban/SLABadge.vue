<template>
  <span
    v-if="status"
    class="sla-badge"
    :class="`sla-badge--${status}`"
    :title="statusLabel"
  >
    <span class="sla-badge__dot"></span>
    <span class="sla-badge__label">{{ shortLabel }}</span>
  </span>
</template>

<script>
export default {
  name: 'SLABadge',
  props: {
    status: {
      type: String,
      default: null,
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
    shortLabel() {
      const labels = {
        on_time: 'On time',
        on_track: 'On track',
        approaching: 'Soon',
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
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 8px 2px 6px;
  border-radius: 10px;
  font-size: 1.05rem;
  font-weight: 600;
  letter-spacing: 0.01em;
  line-height: 1.4;
  white-space: nowrap;
  flex-shrink: 0;
}

.sla-badge__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}

.sla-badge__label {
  line-height: 1;
}

.sla-badge--on_track,
.sla-badge--on_time {
  background: #ecfdf5;
  color: #047857;
}

.sla-badge--on_track .sla-badge__dot,
.sla-badge--on_time .sla-badge__dot {
  background: #10b981;
}

.sla-badge--approaching {
  background: #fffbeb;
  color: #92400e;
}

.sla-badge--approaching .sla-badge__dot {
  background: #f59e0b;
  animation: sla-pulse 2s ease-in-out infinite;
}

.sla-badge--late {
  background: #fff7ed;
  color: #9a3412;
}

.sla-badge--late .sla-badge__dot {
  background: #f97316;
  animation: sla-pulse 1.5s ease-in-out infinite;
}

.sla-badge--expired {
  background: #fef2f2;
  color: #991b1b;
}

.sla-badge--expired .sla-badge__dot {
  background: #ef4444;
  animation: sla-pulse 1s ease-in-out infinite;
}

@keyframes sla-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
</style>
