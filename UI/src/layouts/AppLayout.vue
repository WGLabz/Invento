<template>
  <v-app>
    <v-app-bar
      color="surface"
      height="60"
      elevation="0"
      class="app-topbar"
    >
      <div class="d-flex align-center px-3 ga-2">
        <v-btn
          v-if="mobile"
          icon="mdi-menu"
          variant="text"
          size="small"
          aria-label="Open navigation"
          @click="drawer = !drawer"
        />
        <router-link to="/" class="brand-link d-flex align-center ga-2 text-decoration-none px-1">
          <InventoLogo :size="24" />
          <span class="app-wordmark">Invento</span>
        </router-link>
      </div>

      <v-spacer />

      <div class="px-4 d-flex align-center ga-2">
        <button class="cmd-trigger" @click="paletteOpen = true">
          <v-icon size="14">mdi-magnify</v-icon>
          <span class="d-none sm:inline cmd-trigger__text">Search...</span>
          <span class="cmd-trigger__kbd d-none d-sm-inline">Ctrl+K</span>
        </button>
        <slot name="topbar-actions" />
      </div>
    </v-app-bar>

    <v-navigation-drawer
      v-model="drawer"
      :rail="!mobile && rail"
      :rail-width="56"
      :width="220"
      :permanent="!mobile"
      :temporary="mobile"
      color="surface"
      app
      class="app-sidebar"
    >
      <v-list density="compact" nav class="py-2 px-2">
        <v-tooltip
          v-for="item in navItems"
          :key="item.to"
          :text="item.title"
          location="end"
          :disabled="mobile || !rail"
        >
          <template #activator="{ props }">
            <v-list-item
              v-bind="props"
              :prepend-icon="item.icon"
              :title="item.title"
              :to="item.to"
              :exact="item.exact"
              class="nav-item mb-1"
            />
          </template>
        </v-tooltip>
      </v-list>

      <template #append>
        <v-divider />
        <v-list density="compact" nav class="py-2 px-2">
          <v-tooltip text="Settings" location="end" :disabled="mobile || !rail">
            <template #activator="{ props }">
              <v-list-item
                v-bind="props"
                prepend-icon="mdi-cog-outline"
                title="Settings"
                value="settings"
                :to="{ name: 'Settings' }"
                class="nav-item mb-1"
              />
            </template>
          </v-tooltip>
          <v-tooltip
            v-if="!mobile"
            :text="rail ? 'Expand sidebar' : 'Collapse sidebar'"
            location="end"
            :disabled="!rail"
          >
            <template #activator="{ props }">
              <v-list-item
                v-bind="props"
                :prepend-icon="rail ? 'mdi-chevron-right' : 'mdi-chevron-left'"
                :title="rail ? 'Expand' : 'Collapse'"
                class="nav-item"
                @click="rail = !rail"
              />
            </template>
          </v-tooltip>
        </v-list>
      </template>
    </v-navigation-drawer>

    <v-main>
      <div v-if="isOffline" class="offline-banner" role="alert">
        <v-icon size="14">mdi-wifi-off</v-icon>
        <span>You are offline. Changes may not save until connection returns.</span>
      </div>
      <slot />
    </v-main>

    <CommandPalette v-model="paletteOpen" />
    <NotificationSnackbar />
  </v-app>
</template>

<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { useDisplay } from 'vuetify'
import NotificationSnackbar from '@/components/global/NotificationSnackbar.vue'
import CommandPalette from '@/components/ui/CommandPalette.vue'
import InventoLogo from '@/components/ui/InventoLogo.vue'

const { smAndDown: mobile } = useDisplay()

const drawer = ref(!mobile.value)
const rail = ref(true)
const paletteOpen = ref(false)
const isOffline = ref(typeof navigator !== 'undefined' ? !navigator.onLine : false)

const onOnline = () => { isOffline.value = false }
const onOffline = () => { isOffline.value = true }

onMounted(() => {
  window.addEventListener('online', onOnline)
  window.addEventListener('offline', onOffline)
})

onBeforeUnmount(() => {
  window.removeEventListener('online', onOnline)
  window.removeEventListener('offline', onOffline)
})

watch(mobile, (isMobile) => {
  drawer.value = !isMobile
})

const navItems = [
  { icon: 'mdi-view-dashboard-outline', title: 'Dashboard', to: '/', exact: true },
  { icon: 'mdi-cube-outline', title: 'Components', to: '/components' },
  { icon: 'mdi-shape-outline', title: 'Categories', to: '/categories' },
  { icon: 'mdi-package-variant-closed', title: 'Boxes', to: '/boxes' },
  { icon: 'mdi-briefcase-outline', title: 'Projects', to: '/projects' },
  { icon: 'mdi-account-group-outline', title: 'Vendors', to: '/vendors' },
  { icon: 'mdi-cart-outline', title: 'Purchases', to: '/orders' },
]
</script>

<style scoped>
.app-topbar {
  border-bottom: 1px solid var(--border-hairline) !important;
}

.app-sidebar {
  border-right: 1px solid var(--border-hairline) !important;
}

.brand-link {
  color: var(--ink-primary);
}

.app-wordmark {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink-primary);
}

.cmd-trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  background: var(--bg-canvas);
  border: 1px solid var(--border-hairline);
  border-radius: 4px;
  color: var(--ink-muted);
  font-size: 12px;
  cursor: pointer;
  transition: border-color 0.15s ease, color 0.15s ease;
}

.cmd-trigger:hover {
  border-color: var(--border-strong);
  color: var(--ink-primary);
}

.cmd-trigger__kbd {
  font-size: 10px;
  padding: 1px 5px;
  border: 1px solid var(--border-hairline);
  border-radius: 3px;
  background: var(--bg-surface);
}

.nav-item {
  border-radius: 4px !important;
  color: var(--ink-secondary) !important;
  min-height: 36px !important;
}

.nav-item:hover {
  background-color: var(--bg-subtle) !important;
  color: var(--ink-primary) !important;
}

.nav-item.v-list-item--active {
  background-color: var(--ink-primary) !important;
  color: var(--bg-surface) !important;
}

.nav-item.v-list-item--active :deep(.v-icon) {
  color: var(--bg-surface) !important;
}

.nav-item :deep(.v-list-item-title) {
  font-size: 13px !important;
  font-weight: 500 !important;
}

.offline-banner {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 6px 16px;
  background: var(--ink-primary);
  color: var(--bg-surface);
  font-size: 12px;
  font-weight: 500;
}
</style>
