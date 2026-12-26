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
  background: #09090b;
  color: #ffffff;
  border: 1px solid #09090b;
}

.status-badge--outline {
  background: #ffffff;
  color: #18181b;
  border: 1px solid #a1a1aa;
}

.status-badge--subtle {
  background: #f4f4f5;
  color: #3f3f46;
  border: 1px solid #e4e4e7;
}

.status-badge--muted {
  background: #fafafa;
  color: #71717a;
  border: 1px dashed #d4d4d8;
}

.status-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
}
</style>
