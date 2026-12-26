<template>
  <LoginGate v-if="needsLogin" @authenticated="onAuthenticated" />
  <AppLayout v-else :show-logout="passwordAuthEnabled" @logout="onLogout">
    <router-view />
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useTheme } from 'vuetify'
import { useSettingsStore } from '@/stores/settingsStore'
import apiClient from '@/api/config'
import AppLayout from '@/layouts/AppLayout.vue'
import LoginGate from '@/components/LoginGate.vue'

const theme = useTheme()
const settingsStore = useSettingsStore()

const needsLogin = ref(false)
const passwordAuthEnabled = ref(false)

const checkAuth = async () => {
  try {
    const status = await apiClient.get('/auth/status')
    passwordAuthEnabled.value = !!status?.password_auth_enabled
    needsLogin.value = !!(status?.auth_enabled && !status?.authenticated)
  } catch {
    needsLogin.value = false
  }
}

const onAuthenticated = () => {
  needsLogin.value = false
}

const onLogout = async () => {
  try {
    await apiClient.post('/auth/logout')
  } finally {
    needsLogin.value = true
  }
}

onMounted(async () => {
  theme.global.name.value = settingsStore.darkMode ? 'dark' : 'light'
  await checkAuth()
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
