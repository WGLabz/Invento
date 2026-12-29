<template>
  <LoginGate
    v-if="needsLogin"
    :password-auth-enabled="passwordAuthEnabled"
    @authenticated="onAuthenticated"
  />
  <AppLayout
    v-else
    :class="{ 'compact-mode': settingsStore.compactMode }"
    :show-logout="passwordAuthEnabled && isAuthenticated"
    :show-login="authEnabled && !isAuthenticated"
    @login="needsLogin = true"
    @logout="onLogout"
  >
    <router-view />
  </AppLayout>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useTheme } from 'vuetify'
import { useSettingsStore } from '@/stores/settingsStore'
import apiClient from '@/api/config'
import AppLayout from '@/layouts/AppLayout.vue'
import LoginGate from '@/components/LoginGate.vue'

const theme = useTheme()
const settingsStore = useSettingsStore()

const needsLogin = ref(false)
const authEnabled = ref(false)
const authRequireRead = ref(false)
const passwordAuthEnabled = ref(false)
const isAuthenticated = ref(false)

const checkAuth = async () => {
  try {
    const status = await apiClient.get('/auth/status')
    authEnabled.value = !!status?.auth_enabled
    authRequireRead.value = !!status?.auth_require_read
    passwordAuthEnabled.value = !!status?.password_auth_enabled
    isAuthenticated.value = !!status?.authenticated
    needsLogin.value = !!(authEnabled.value && authRequireRead.value && !isAuthenticated.value)
  } catch {
    needsLogin.value = false
  }
}

const onAuthenticated = async () => {
  isAuthenticated.value = true
  needsLogin.value = false
  await checkAuth()
}

const onLogout = async () => {
  try {
    await apiClient.post('/auth/logout')
  } finally {
    isAuthenticated.value = false
    needsLogin.value = authRequireRead.value
  }
}

const onAuthRequired = () => {
  if (authEnabled.value) {
    isAuthenticated.value = false
    needsLogin.value = true
  }
}

onMounted(async () => {
  theme.global.name.value = settingsStore.darkMode ? 'dark' : 'light'
  window.addEventListener('invento:auth-required', onAuthRequired)
  await checkAuth()
})

onBeforeUnmount(() => {
  window.removeEventListener('invento:auth-required', onAuthRequired)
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

.compact-mode .v-table > .v-table__wrapper > table > tbody > tr > td,
.compact-mode .v-table > .v-table__wrapper > table > thead > tr > th {
  padding-top: 4px !important;
  padding-bottom: 4px !important;
  height: 32px !important;
}

.compact-mode .v-container {
  padding: 12px !important;
}
</style>
