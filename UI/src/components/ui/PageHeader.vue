<template>
  <div class="page-header d-flex align-end justify-space-between flex-wrap ga-3 mb-5">
    <div class="min-w-0">
      <div v-if="backTo" class="mb-2">
        <v-btn
          variant="text"
          size="small"
          density="compact"
          :to="backTo"
          class="px-0 text-medium-emphasis back-link"
        >
          <v-icon start size="14">mdi-arrow-left</v-icon>
          {{ backLabel }}
        </v-btn>
      </div>
      <h1 class="page-title text-truncate">{{ title }}</h1>
      <p v-if="subtitle" class="page-subtitle">{{ subtitle }}</p>
    </div>
    <div v-if="$slots.actions" class="d-flex align-center ga-2 flex-shrink-0">
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  backTo: { type: [String, Object], default: null },
  backLabel: { type: String, default: 'Back' },
})
</script>

<style scoped>
.back-link {
  text-transform: none !important;
  font-size: 12px !important;
  font-weight: 500 !important;
  letter-spacing: 0 !important;
}

.min-w-0 {
  min-width: 0;
}
</style>
