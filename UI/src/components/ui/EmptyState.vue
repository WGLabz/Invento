<template>
  <div class="empty-state">
    <v-icon :size="size" class="empty-state__icon">{{ icon }}</v-icon>
    <div class="empty-state__title">{{ title }}</div>
    <div v-if="description" class="empty-state__desc">{{ description }}</div>
    <div v-if="$slots.actions" class="mt-3">
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  icon: { type: String, default: 'mdi-inbox-outline' },
  title: { type: String, default: 'Nothing here yet' },
  description: { type: String, default: '' },
  size: { type: [Number, String], default: 28 },
})
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 40px 16px;
  gap: 6px;
}

.empty-state__icon {
  color: var(--ink-muted);
}

.empty-state__title {
  font-size: 13px;
  font-weight: 500;
  color: var(--ink-secondary);
}

.empty-state__desc {
  font-size: 12px;
  color: var(--ink-muted);
  max-width: 320px;
}
</style>
