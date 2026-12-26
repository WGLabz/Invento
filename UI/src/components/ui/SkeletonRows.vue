<template>
  <div class="skeleton-wrap" aria-busy="true" aria-label="Loading">
    <div v-for="n in rows" :key="n" class="skeleton-row">
      <div class="skeleton-bar skeleton-bar--wide" />
      <div class="skeleton-bar skeleton-bar--mid" />
      <div class="skeleton-bar skeleton-bar--short" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  rows: { type: Number, default: 6 },
})
</script>

<style scoped>
.skeleton-wrap {
  padding: 12px 16px;
}

.skeleton-row {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 14px 0;
  border-bottom: 1px solid var(--bg-subtle);
}

.skeleton-row:last-child {
  border-bottom: none;
}

.skeleton-bar {
  height: 12px;
  border-radius: 3px;
  background: var(--bg-subtle);
  animation: pulse 1.2s ease-in-out infinite;
}

.skeleton-bar--wide {
  flex: 2;
}

.skeleton-bar--mid {
  flex: 1;
}

.skeleton-bar--short {
  width: 72px;
}

@keyframes pulse {
  0%, 100% { opacity: 0.55; }
  50% { opacity: 1; }
}
</style>
