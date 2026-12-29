<template>
  <v-app>
    <v-app-bar
      color="surface"
      height="44"
      elevation="0"
      class="app-topbar"
    >
      <div class="d-flex align-center px-2 ga-2">
        <v-btn
          v-if="mobile"
          icon="mdi-menu"
          variant="text"
          size="small"
          aria-label="Open navigation"
          @click="drawer = !drawer"
        />
        <router-link to="/" class="brand-link d-flex align-center ga-2 text-decoration-none px-1">
          <InventoLogo :size="20" />
          <span class="app-wordmark">Invento</span>
        </router-link>
      </div>

      <v-spacer />

      <button class="cmd-trigger cmd-trigger--center" @click="paletteOpen = true">
        <v-icon size="14">mdi-magnify</v-icon>
        <span class="d-none d-sm-inline cmd-trigger__text">Search...</span>
        <span class="cmd-trigger__kbd d-none d-sm-inline">Ctrl+K</span>
      </button>

      <v-spacer />

      <div class="px-3 d-flex align-center ga-2">
        <v-menu location="bottom end">
          <template #activator="{ props: menuProps }">
            <v-btn
              v-bind="menuProps"
              color="primary"
              size="small"
              density="compact"
              prepend-icon="mdi-plus"
              aria-label="Quick add"
            >
              Add
            </v-btn>
          </template>
          <v-list density="compact" min-width="180">
            <v-list-item prepend-icon="mdi-cube-outline" title="Component" @click="openQuickAdd('component')" />
            <v-list-item prepend-icon="mdi-package-variant-closed" title="Storage Box" @click="openQuickAdd('box')" />
            <v-list-item prepend-icon="mdi-shape-outline" title="Category" @click="openQuickAdd('category')" />
            <v-list-item prepend-icon="mdi-store-outline" title="Vendor" @click="openQuickAdd('vendor')" />
            <v-divider class="my-1" />
            <v-list-item prepend-icon="mdi-cart-plus" title="Purchase Order" to="/purchaseorder" />
          </v-list>
        </v-menu>

        <slot name="topbar-actions" />
      </div>
    </v-app-bar>

    <v-navigation-drawer
      v-model="drawer"
      :rail="!mobile && rail"
      :rail-width="52"
      :width="196"
      :permanent="!mobile"
      :temporary="mobile"
      color="surface"
      app
      class="app-sidebar"
    >
      <div class="py-2 px-2">
        <div v-for="group in navGroups" :key="group.label" class="nav-group">
          <div v-if="!rail || mobile" class="nav-group-label">{{ group.label }}</div>
          <v-divider v-else class="my-1 mx-1" />
          <v-list density="compact" nav class="pa-0">
            <v-tooltip
              v-for="item in group.items"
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
                  class="nav-item"
                />
              </template>
            </v-tooltip>
          </v-list>
        </div>
      </div>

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
          <v-tooltip v-if="showLogin" text="Sign in" location="end" :disabled="mobile || !rail">
            <template #activator="{ props: liProps }">
              <v-list-item
                v-bind="liProps"
                prepend-icon="mdi-login"
                title="Sign in"
                class="nav-item mb-1"
                @click="$emit('login')"
              />
            </template>
          </v-tooltip>
          <v-tooltip v-if="showLogout" text="Sign out" location="end" :disabled="mobile || !rail">
            <template #activator="{ props: loProps }">
              <v-list-item
                v-bind="loProps"
                prepend-icon="mdi-logout"
                title="Sign out"
                class="nav-item mb-1"
                @click="$emit('logout')"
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

    <CommandPalette v-model="paletteOpen" @quick-add="onPaletteQuickAdd" />
    <ComponentFormDialog
      v-model="quickCompOpen"
      :initial-name="quickCompName"
      :categories="categoryStore.categories"
      :boxes="boxStore.boxes"
      @success="handleQuickCompSaved"
      @category-added="refreshCategories"
      @box-added="refreshBoxes"
    />
    <BoxFormDialog v-model="quickBoxOpen" @success="handleQuickBoxSaved" />
    <CategoryFormDialog v-model="quickCatOpen" @success="handleQuickCatSaved" />
    <VendorFormDialog v-model="quickVendorOpen" @success="handleQuickVendorSaved" />
    <NotificationSnackbar />
  </v-app>
</template>

<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { useDisplay } from 'vuetify'
import NotificationSnackbar from '@/components/global/NotificationSnackbar.vue'
import CommandPalette from '@/components/ui/CommandPalette.vue'
import InventoLogo from '@/components/ui/InventoLogo.vue'
import ComponentFormDialog from '@/components/dialogs/ComponentFormDialog.vue'
import BoxFormDialog from '@/components/dialogs/BoxFormDialog.vue'
import CategoryFormDialog from '@/components/dialogs/CategoryFormDialog.vue'
import VendorFormDialog from '@/components/dialogs/VendorFormDialog.vue'
import stockService from '@/api/services/stockService'
import { useCategoryStore } from '@/stores/categoryStore'
import { useBoxStore } from '@/stores/boxStore'
import { useStockStore } from '@/stores/stockStore'
import { useVendorStore } from '@/stores/vendorStore'
import { useNotification } from '@/composables/useNotification'

defineProps({
  showLogout: { type: Boolean, default: false },
  showLogin: { type: Boolean, default: false },
})
defineEmits(['logout', 'login'])

const { smAndDown: mobile } = useDisplay()
const categoryStore = useCategoryStore()
const boxStore = useBoxStore()
const stockStore = useStockStore()
const vendorStore = useVendorStore()
const { success, error } = useNotification()

const drawer = ref(!mobile.value)
const rail = ref(false)
const paletteOpen = ref(false)
const quickCompOpen = ref(false)
const quickCompName = ref('')
const quickBoxOpen = ref(false)
const quickCatOpen = ref(false)
const quickVendorOpen = ref(false)
const isOffline = ref(typeof navigator !== 'undefined' ? !navigator.onLine : false)

const refreshCategories = () => categoryStore.allCategories()
const refreshBoxes = () => boxStore.fetchBoxes({ page: 1, page_size: 200 })

const openQuickAdd = async (type, initialName = '') => {
  if (type === 'component') {
    quickCompName.value = initialName
    await Promise.all([
      categoryStore.categories.length ? null : refreshCategories(),
      boxStore.boxes.length ? null : refreshBoxes(),
    ])
    quickCompOpen.value = true
  } else if (type === 'box') {
    quickBoxOpen.value = true
  } else if (type === 'category') {
    quickCatOpen.value = true
  } else if (type === 'vendor') {
    quickVendorOpen.value = true
  }
}

const onPaletteQuickAdd = ({ type, query }) => openQuickAdd(type, query)

const handleQuickCompSaved = async ({ data }) => {
  try {
    await stockService.createComponent(data)
    success('Component added')
    await Promise.all([
      stockStore.fetchStocks({ page: 1, itemsPerPage: 25 }, true),
      stockStore.fetchStockGist(),
    ])
  } catch (err) {
    error(err?.response?.data?.detail || err?.message || 'Failed to add component')
  }
}

const handleQuickBoxSaved = async () => {
  success('Storage box added')
  await refreshBoxes()
}

const handleQuickCatSaved = async () => {
  success('Category added')
  await refreshCategories()
}

const handleQuickVendorSaved = async () => {
  success('Vendor added')
  await vendorStore.fetchVendors()
}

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

const navGroups = [
  {
    label: 'Overview',
    items: [
      { icon: 'mdi-view-dashboard-outline', title: 'Dashboard', to: '/', exact: true },
    ],
  },
  {
    label: 'Inventory',
    items: [
      { icon: 'mdi-cube-outline', title: 'Components', to: '/components' },
      { icon: 'mdi-shape-outline', title: 'Categories', to: '/categories' },
      { icon: 'mdi-package-variant-closed', title: 'Boxes', to: '/boxes' },
    ],
  },
  {
    label: 'Operations',
    items: [
      { icon: 'mdi-briefcase-outline', title: 'Projects', to: '/projects' },
      { icon: 'mdi-account-group-outline', title: 'Vendors', to: '/vendors' },
      { icon: 'mdi-cart-outline', title: 'Purchases', to: '/orders' },
    ],
  },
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
  font-size: 14px;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink-primary);
}

.nav-group {
  margin-bottom: 10px;
}

.nav-group-label {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--ink-muted);
  padding: 2px 8px 4px;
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

.cmd-trigger--center {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  width: min(360px, 42vw);
  justify-content: flex-start;
}

.cmd-trigger__text {
  flex: 1;
  text-align: left;
}

@media (max-width: 600px) {
  .cmd-trigger--center {
    position: static;
    transform: none;
    width: auto;
  }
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
  border-radius: 5px !important;
  color: var(--ink-secondary) !important;
  min-height: 30px !important;
  padding-inline: 8px !important;
  margin-bottom: 2px;
  position: relative;
}

.nav-item:hover {
  background-color: var(--bg-subtle) !important;
  color: var(--ink-primary) !important;
}

.nav-item.v-list-item--active {
  background-color: var(--accent-soft) !important;
  color: var(--accent) !important;
}

.nav-item.v-list-item--active::before {
  content: '';
  position: absolute;
  left: -8px;
  top: 5px;
  bottom: 5px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--accent);
}

.nav-item.v-list-item--active :deep(.v-icon) {
  color: var(--accent) !important;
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
