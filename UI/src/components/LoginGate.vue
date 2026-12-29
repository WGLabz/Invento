<template>
  <v-app>
    <div class="login-wrap">
      <v-card class="login-card pa-6" elevation="0" width="340">
        <div class="d-flex align-center ga-2 mb-4">
          <InventoLogo :size="24" />
          <span class="login-brand">Invento</span>
        </div>
        <h1 class="login-title mb-1">Sign in</h1>
        <p class="text-caption text-medium-emphasis mb-4">
          {{ passwordAuthEnabled
            ? 'Enter the credentials configured in your environment.'
            : 'Enter your INVENTO_API_KEY to continue.' }}
        </p>

        <v-alert v-if="errMsg" type="error" variant="tonal" density="compact" class="mb-3">
          {{ errMsg }}
        </v-alert>

        <v-form v-if="passwordAuthEnabled" @submit.prevent="submit">
          <v-text-field
            v-model="username"
            label="Username"
            autocomplete="username"
            autofocus
            class="mb-3"
            hide-details
          />
          <v-text-field
            v-model="password"
            label="Password"
            type="password"
            autocomplete="current-password"
            class="mb-4"
            hide-details
          />
          <v-btn type="submit" color="primary" block :loading="loading">
            Sign in
          </v-btn>
        </v-form>

        <v-form v-else @submit.prevent="submitApiKey">
          <v-text-field
            v-model="apiKey"
            label="API Key"
            type="password"
            autofocus
            class="mb-4"
            hide-details
          />
          <v-btn type="submit" color="primary" block :loading="loading">
            Continue
          </v-btn>
        </v-form>
      </v-card>
    </div>
  </v-app>
</template>

<script setup>
import { ref } from 'vue'
import apiClient from '@/api/config'
import InventoLogo from '@/components/ui/InventoLogo.vue'

defineProps({
  passwordAuthEnabled: { type: Boolean, default: true },
})
const emit = defineEmits(['authenticated'])

const username = ref('')
const password = ref('')
const apiKey = ref('')
const loading = ref(false)
const errMsg = ref('')

const submit = async () => {
  errMsg.value = ''
  loading.value = true
  try {
    const res = await apiClient.post('/auth/login', {
      username: username.value,
      password: password.value,
    })
    emit('authenticated', res?.username || username.value)
  } catch (err) {
    errMsg.value = err?.response?.data?.detail || 'Invalid username or password'
  } finally {
    loading.value = false
  }
}

const submitApiKey = async () => {
  errMsg.value = ''
  const trimmed = apiKey.value.trim()
  if (!trimmed) {
    errMsg.value = 'API key is required'
    return
  }
  loading.value = true
  try {
    localStorage.setItem('invento_api_key', trimmed)
    const status = await apiClient.get('/auth/status')
    if (!status?.authenticated) {
      localStorage.removeItem('invento_api_key')
      errMsg.value = 'Invalid API key'
      return
    }
    emit('authenticated', 'api-key')
  } catch (err) {
    localStorage.removeItem('invento_api_key')
    errMsg.value = err?.response?.data?.detail || 'Failed to verify API key'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-canvas);
  padding: 16px;
}

.login-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
}

.login-brand {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--ink-primary);
}

.login-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--ink-primary);
}
</style>
