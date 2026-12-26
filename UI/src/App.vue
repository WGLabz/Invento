<template>
  <v-app>
    <v-app-bar
      color="surface"
      density="compact"
      height="52"
      elevation="0"
      class="app-topbar"
    >
      <div class="d-flex align-center px-4">
        <span class="app-wordmark">Invento</span>
      </div>
      <v-spacer />
      <div class="px-4 text-caption text-medium-emphasis d-none d-sm-flex align-center ga-1">
        <span>Inventory</span>
      </div>
    </v-app-bar>

    <v-navigation-drawer
      v-model="drawer"
      :rail="rail"
      :rail-width="56"
      :width="220"
      color="surface"
      permanent
      app
      class="app-sidebar"
    >
      <v-list density="compact" nav class="py-2 px-2">
        <v-list-item
          v-for="item in navItems"
          :key="item.to"
          :prepend-icon="item.icon"
          :title="item.title"
          :to="item.to"
          :exact="item.exact"
          class="nav-item mb-1"
        />
      </v-list>

      <template #append>
        <v-divider class="border-opacity-100" color="#e4e4e7" />
        <v-list density="compact" nav class="py-2 px-2">
          <v-list-item
            prepend-icon="mdi-cog-outline"
            title="Settings"
            value="settings"
            :to="{ name: 'Settings' }"
            class="nav-item mb-1"
          />
          <v-list-item
            :prepend-icon="rail ? 'mdi-chevron-right' : 'mdi-chevron-left'"
            :title="rail ? 'Expand' : 'Collapse'"
            class="nav-item"
            @click="rail = !rail"
          />
        </v-list>
      </template>
    </v-navigation-drawer>

    <v-main>
      <router-view />
    </v-main>
    <NotificationSnackbar />
  </v-app>
</template>

<script setup>
import NotificationSnackbar from '@/components/global/NotificationSnackbar.vue'
import { ref } from 'vue'

const drawer = ref(true)
const rail = ref(true)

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

<style>
.app-topbar {
  border-bottom: 1px solid #e4e4e7 !important;
}

.app-sidebar {
  border-right: 1px solid #e4e4e7 !important;
}

.app-wordmark {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: #09090b;
}

.nav-item {
  border-radius: 4px !important;
  color: #52525b !important;
  min-height: 36px !important;
}

.nav-item:hover {
  background-color: #f4f4f5 !important;
  color: #09090b !important;
}

.nav-item.v-list-item--active {
  background-color: #09090b !important;
  color: #ffffff !important;
}

.nav-item.v-list-item--active .v-icon {
  color: #ffffff !important;
}

.nav-item .v-list-item-title {
  font-size: 13px !important;
  font-weight: 500 !important;
}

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
