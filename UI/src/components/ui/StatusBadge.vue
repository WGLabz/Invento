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
  if (['solid', 'outline', 'subtle', 'muted', 'success', 'warning', 'error'].includes(props.variant)) {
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

.status-badge--success {
  background: rgba(22, 163, 74, 0.1);
  color: #15803d;
  border: 1px solid rgba(22, 163, 74, 0.28);
}

.status-badge--warning {
  background: rgba(245, 158, 11, 0.12);
  color: #b45309;
  border: 1px solid rgba(245, 158, 11, 0.34);
}

.status-badge--error {
  background: rgba(220, 38, 38, 0.1);
  color: #b91c1c;
  border: 1px solid rgba(220, 38, 38, 0.28);
}

:global(.v-theme--dark) .status-badge--success {
  background: rgba(34, 197, 94, 0.16);
  color: #4ade80;
  border-color: rgba(34, 197, 94, 0.35);
}

:global(.v-theme--dark) .status-badge--warning {
  background: rgba(245, 158, 11, 0.16);
  color: #fbbf24;
  border-color: rgba(245, 158, 11, 0.35);
}

:global(.v-theme--dark) .status-badge--error {
  background: rgba(239, 68, 68, 0.16);
  color: #f87171;
  border-color: rgba(239, 68, 68, 0.35);
}

.status-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
}
</style>
