<template>
  <div class="start-form-submitted">
    <div class="start-form-submitted__icon">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width="48"
        height="48"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <circle cx="12" cy="12" r="10" />
        <polyline points="9 12 11 14 15 10" />
      </svg>
    </div>
    <h2 class="start-form-submitted__heading">Your submission was received</h2>
    <p class="start-form-submitted__sub">Thank you for your submission.</p>
    <button
      type="button"
      class="start-form-submitted__reset"
      @click="$emit('reset')"
    >
      Submit another response
    </button>
  </div>
</template>

<script setup>
defineEmits(['reset'])
</script>

<style scoped>
.start-form-submitted {
  text-align: center;
  padding: 48px 24px;
}

.start-form-submitted__icon {
  color: var(--color-success-500, #22c55e);
  margin-bottom: 16px;
}

.start-form-submitted__heading {
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--color-neutral-900, #111827);
  margin: 0 0 8px;
}

.start-form-submitted__sub {
  color: var(--color-neutral-500, #6b7280);
  margin: 0 0 24px;
}

.start-form-submitted__reset {
  background: none;
  border: none;
  color: var(--color-primary-600, #4f46e5);
  font-size: 0.9rem;
  cursor: pointer;
  text-decoration: underline;
  padding: 0;
}

.start-form-submitted__reset:hover {
  color: var(--color-primary-800, #3730a3);
}
</style>
