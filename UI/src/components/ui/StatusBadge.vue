<template>
  <span class="status-badge" :class="`status-badge--${tone}`">
    <span v-if="dot" class="status-dot" />
    <slot>{{ label }}</slot>
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  label: { type: String, default: '' },
  variant: { type: String, default: 'neutral' }, // solid | outline | subtle | muted
  dot: { type: Boolean, default: false },
})

const tone = computed(() => {
  if (['solid', 'outline', 'subtle', 'muted'].includes(props.variant)) {
    return props.variant
  }
  const l = props.label.toLowerCase()
  if (['in stock', 'delivered', 'complete', 'completed', 'active', 'published'].includes(l)) {
    return 'solid'
  }
  if (['pending', 'planning', 'testing', 'in progress', 'low stock'].includes(l)) {
    return 'outline'
  }
  if (['no stock', 'out of stock', 'empty', 'cancelled'].includes(l)) {
    return 'muted'
  }
  return 'subtle'
})
</script>

<style scoped>
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
  line-height: 1.5;
  white-space: nowrap;
}

.status-badge--solid {
  background: var(--ink-primary);
  color: var(--bg-surface);
  border: 1px solid var(--ink-primary);
}

.status-badge--outline {
  background: var(--bg-surface);
  color: var(--ink-primary);
  border: 1px solid var(--border-strong);
}

.status-badge--subtle {
  background: var(--bg-subtle);
  color: var(--ink-secondary);
  border: 1px solid var(--border-hairline);
}

.status-badge--muted {
  background: var(--bg-canvas);
  color: var(--ink-muted);
  border: 1px dashed var(--border-strong);
}

.status-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
}
</style>
