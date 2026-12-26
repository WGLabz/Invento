<template>
  <AppLayout>
    <router-view />
  </AppLayout>
</template>

<script setup>
import { onMounted } from 'vue'
import { useTheme } from 'vuetify'
import { useSettingsStore } from '@/stores/settingsStore'
import AppLayout from '@/layouts/AppLayout.vue'

const theme = useTheme()
const settingsStore = useSettingsStore()

onMounted(() => {
  theme.global.name.value = settingsStore.darkMode ? 'dark' : 'light'
})
</script>

<style>
.v-btn .v-icon,
.v-field .v-icon,
.base-button .v-icon {
  opacity: 1 !important;
  display: inline-flex !important;
}

.v-btn__content {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
}

.v-btn__content .v-icon {
  opacity: 1 !important;
}

.v-field__prepend-inner,
.v-field__append-inner {
  display: flex !important;
  align-items: center !important;
}
</style>
