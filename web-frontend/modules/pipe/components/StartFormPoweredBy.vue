<template>
  <div class="start-form-powered-by">
    Powered by
    <a
      href="https://baserow.io"
      target="_blank"
      rel="noopener noreferrer"
      title="Baserow - open source no-code database tool"
      class="start-form-powered-by__link"
    >
      Baserow
    </a>
  </div>
</template>

<style scoped>
.start-form-powered-by {
  text-align: center;
  color: var(--color-neutral-400, #9ca3af);
  font-size: 0.8rem;
  padding: 24px 0 16px;
}

.start-form-powered-by__link {
  color: var(--color-neutral-500, #6b7280);
  text-decoration: none;
  font-weight: 600;
}

.start-form-powered-by__link:hover {
  text-decoration: underline;
  color: var(--color-neutral-700, #374151);
}
</style>
