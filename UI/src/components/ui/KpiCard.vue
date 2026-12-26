<template>
  <v-card
    class="kpi-card pa-4"
    :class="{ 'kpi-card--clickable': !!to, 'kpi-card--active': active }"
    elevation="0"
    @click="$emit('click')"
  >
    <div class="d-flex align-center justify-space-between mb-2">
      <span class="kpi-label">{{ label }}</span>
      <v-icon v-if="icon" size="16" color="#71717a">{{ icon }}</v-icon>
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
  active: { type: Boolean, default: false },
})

defineEmits(['click'])
</script>

<style scoped>
.kpi-card {
  background: #ffffff;
  border: 1px solid #e4e4e7;
  border-radius: 6px;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.kpi-card--clickable {
  cursor: pointer;
}

.kpi-card--clickable:hover {
  border-color: #a1a1aa;
}

.kpi-card--active {
  border-color: #09090b;
  background: #fafafa;
}

.kpi-label {
  font-size: 12px;
  font-weight: 500;
  color: #52525b;
}

.kpi-value {
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: #09090b;
  line-height: 1.2;
}

.kpi-meta {
  font-size: 12px;
  color: #71717a;
  margin-top: 4px;
}
</style>
