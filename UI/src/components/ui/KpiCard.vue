<template>
  <v-card
    class="kpi-card px-3 py-2"
    :class="{ 'kpi-card--clickable': !!to || clickable, 'kpi-card--active': active }"
    elevation="0"
    @click="$emit('click')"
  >
    <div class="d-flex align-center justify-space-between mb-1">
      <span class="kpi-label">{{ label }}</span>
      <v-icon v-if="icon" size="14" class="kpi-icon">{{ icon }}</v-icon>
    </div>
    <div class="kpi-value tabular-nums">{{ value }}</div>
    <div v-if="meta" class="kpi-meta">{{ meta }}</div>
  </v-card>
</template>

<script setup>
defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], required: true },
  meta: { type: String, default: '' },
  icon: { type: String, default: '' },
  to: { type: [String, Object], default: null },
  clickable: { type: Boolean, default: false },
  active: { type: Boolean, default: false },
})

defineEmits(['click'])
</script>

<style scoped>
.kpi-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 6px;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.kpi-card--clickable {
  cursor: pointer;
}

.kpi-card--clickable:hover {
  border-color: var(--border-strong);
}

.kpi-card--active {
  border-color: var(--ink-primary) !important;
  background: var(--bg-canvas);
}

.kpi-label {
  font-size: 11px;
  font-weight: 500;
  color: var(--ink-secondary);
}

.kpi-value {
  font-size: 19px;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink-primary);
  line-height: 1.15;
}

.kpi-icon {
  color: var(--ink-muted);
}

.kpi-meta {
  font-size: 11px;
  color: var(--ink-muted);
  margin-top: 2px;
}
</style>
