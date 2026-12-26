<template>
  <div class="data-toolbar d-flex align-center flex-wrap ga-2 mb-3">
    <v-text-field
      :model-value="modelValue"
      :placeholder="placeholder"
      prepend-inner-icon="mdi-magnify"
      variant="outlined"
      density="compact"
      clearable
      hide-details
      class="data-toolbar__search"
      @update:model-value="onInput"
      @click:clear="emitImmediate('')"
      @keyup.enter="emitImmediate(modelValue)"
    />
    <div v-if="$slots.filters" class="d-flex align-center ga-2">
      <slot name="filters" />
    </div>
    <div v-if="$slots.actions" class="d-flex align-center ga-2 ml-auto">
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  placeholder: { type: String, default: 'Search...' },
  debounce: { type: Number, default: 250 },
})

const emit = defineEmits(['update:modelValue', 'search'])

let timer = null

const emitImmediate = (val) => {
  if (timer) clearTimeout(timer)
  const v = val ?? ''
  emit('update:modelValue', v)
  emit('search', v)
}

const onInput = (val) => {
  const v = val ?? ''
  emit('update:modelValue', v)
  if (timer) clearTimeout(timer)
  timer = setTimeout(() => emit('search', v), props.debounce)
}

onBeforeUnmount(() => {
  if (timer) clearTimeout(timer)
})
</script>

<style scoped>
.data-toolbar__search {
  flex: 1 1 260px;
  max-width: 440px;
  background: var(--bg-surface);
}
</style>
