<template>
  <v-container fluid class="dashboard-page pa-6">
    <!-- Loading -->
    <div v-if="loading" class="d-flex flex-column align-center justify-center py-16">
      <v-progress-circular indeterminate color="primary" size="28" width="2" />
      <span class="mt-3 text-caption text-medium-emphasis">Loading overview...</span>
    </div>

    <template v-else>
      <!-- Header -->
      <div class="d-flex align-end justify-space-between mb-6">
        <div>
          <h1 class="page-title">Dashboard</h1>
          <p class="page-subtitle">Overview of components, storage, orders, and projects.</p>
        </div>
      </div>

      <!-- Primary KPIs -->
      <v-row dense class="mb-4">
        <v-col
          v-for="kpi in primaryKpis"
          :key="kpi.label"
          cols="12"
          sm="6"
          lg="3"
        >
          <v-card
            class="kpi-card pa-4"
            elevation="0"
            @click="kpi.to && router.push(kpi.to)"
          >
            <div class="d-flex align-center justify-space-between mb-3">
              <span class="kpi-label">{{ kpi.label }}</span>
              <v-icon size="16" class="text-medium-emphasis">{{ kpi.icon }}</v-icon>
            </div>
            <div class="kpi-value tabular-nums">{{ kpi.value }}</div>
            <div class="kpi-meta">{{ kpi.meta }}</div>
          </v-card>
        </v-col>
      </v-row>

      <!-- Secondary KPIs -->
      <v-row dense class="mb-6">
        <v-col
          v-for="kpi in secondaryKpis"
          :key="kpi.label"
          cols="6"
          sm="3"
        >
          <div class="mini-stat px-4 py-3" @click="kpi.to && router.push(kpi.to)">
            <span class="mini-stat-label">{{ kpi.label }}</span>
            <span class="mini-stat-value tabular-nums">{{ kpi.value }}</span>
          </div>
        </v-col>
      </v-row>

      <!-- Main Grid -->
      <v-row dense>
        <!-- Category Distribution -->
        <v-col cols="12" lg="7">
          <v-card class="panel-card h-100" elevation="0">
            <div class="panel-header d-flex align-center justify-space-between">
              <div>
                <h2 class="panel-title">Categories</h2>
                <p class="panel-subtitle">Component distribution across top categories</p>
              </div>
              <v-btn
                variant="text"
                size="small"
                color="primary"
                class="px-2"
                to="/categories"
              >
                View all
                <v-icon end size="14">mdi-arrow-right</v-icon>
              </v-btn>
            </div>

            <div class="pa-4">
              <div v-if="categoryDistribution.length === 0" class="empty-block">
                <v-icon size="24" class="text-medium-emphasis">mdi-shape-outline</v-icon>
                <span>No category data yet</span>
              </div>

              <div v-else class="d-flex flex-column ga-3">
                <div
                  v-for="cat in categoryDistribution"
                  :key="cat.category_id"
                  class="cat-row"
                  @click="router.push({ path: '/components', query: { search: cat.category_name } })"
                >
                  <div class="d-flex align-center justify-space-between mb-1">
                    <span class="cat-name">{{ cat.category_name }}</span>
                    <span class="cat-count tabular-nums">
                      {{ cat.component_count }} <span class="text-medium-emphasis">({{ cat.percentage }}%)</span>
                    </span>
                  </div>
                  <div class="bar-track">
                    <div
                      class="bar-fill"
                      :style="{ width: `${Math.min(cat.percentage, 100)}%` }"
                    />
                  </div>
                </div>
              </div>
            </div>
          </v-card>
        </v-col>

        <!-- Right Column: Quick Actions + Recent Activity -->
        <v-col cols="12" lg="5" class="d-flex flex-column ga-3">
          <!-- Quick Actions -->
          <v-card class="panel-card" elevation="0">
            <div class="panel-header">
              <h2 class="panel-title">Quick actions</h2>
            </div>
            <div class="pa-3">
              <v-row dense>
                <v-col v-for="action in quickActions" :key="action.title" cols="6">
                  <button class="action-tile" @click="router.push(action.route)">
                    <v-icon size="16" class="mr-2">{{ action.icon }}</v-icon>
                    <span>{{ action.title }}</span>
                  </button>
                </v-col>
              </v-row>
            </div>
          </v-card>

          <!-- Recent Activity -->
          <v-card class="panel-card flex-grow-1" elevation="0">
            <div class="panel-header">
              <h2 class="panel-title">Recent activity</h2>
              <p class="panel-subtitle">Latest components and orders</p>
            </div>
            <div class="pa-3">
              <div v-if="recentActivity.length === 0" class="empty-block py-8">
                <v-icon size="24" class="text-medium-emphasis">mdi-clock-outline</v-icon>
                <span>No recent activity yet</span>
              </div>

              <div v-else class="activity-list">
                <div
                  v-for="(item, idx) in recentActivity"
                  :key="idx"
                  class="activity-row"
                >
                  <div class="activity-dot" />
                  <div class="flex-grow-1 min-w-0">
                    <div class="activity-title text-truncate">{{ item.activity_title }}</div>
                    <div class="activity-meta text-truncate">{{ item.activity_details }}</div>
                  </div>
                  <span class="activity-time text-no-wrap">{{ item.time_ago }}</span>
                </div>
              </div>
            </div>
          </v-card>
        </v-col>
      </v-row>
    </template>

  </v-container>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRouter } from 'vue-router'
import dashboardService from '@/api/services/dashboardService'
import { useSettingsStore } from '@/stores/settingsStore'
import { useNotification } from '@/composables/useNotification'

const router = useRouter()
const settingsStore = useSettingsStore()

const loading = ref(true)
const { error } = useNotification()

const dashboardStats = ref({
  total_components: 0,
  total_categories: 0,
  total_storage_boxes: 0,
  active_projects: 0,
  youtube_projects: 0,
  total_vendors: 0,
  total_orders: 0,
  pending_orders: 0,
  total_order_value: 0,
  published_videos: 0,
})

const categoryDistribution = ref([])
const recentActivity = ref([])

const quickActions = [
  { title: 'Components', icon: 'mdi-plus', route: '/components' },
  { title: 'New Order', icon: 'mdi-cart-plus', route: '/purchaseorder' },
  { title: 'Projects', icon: 'mdi-briefcase-outline', route: '/projects' },
  { title: 'Vendors', icon: 'mdi-account-plus-outline', route: '/vendors' },
]

const formatNumber = (num) => new Intl.NumberFormat('en-IN').format(num || 0)

const formatCurrency = (val) => {
  const num = Number(val || 0)
  return `₹${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(num)}`
}

const primaryKpis = computed(() => [
  {
    label: 'Components',
    value: formatNumber(dashboardStats.value.total_components),
    meta: 'Tracked catalog parts',
    icon: 'mdi-cube-outline',
    to: '/components',
  },
  {
    label: 'Orders',
    value: formatNumber(dashboardStats.value.total_orders),
    meta: `${formatNumber(dashboardStats.value.pending_orders)} pending`,
    icon: 'mdi-cart-outline',
    to: '/orders',
  },
  {
    label: 'Total Spend',
    value: formatCurrency(dashboardStats.value.total_order_value),
    meta: 'All purchase orders',
    icon: 'mdi-currency-inr',
    to: '/orders',
  },
  {
    label: 'Active Projects',
    value: formatNumber(dashboardStats.value.active_projects),
    meta: `${formatNumber(dashboardStats.value.youtube_projects)} YouTube`,
    icon: 'mdi-briefcase-outline',
    to: '/projects',
  },
])

const secondaryKpis = computed(() => [
  { label: 'Storage boxes', value: formatNumber(dashboardStats.value.total_storage_boxes), to: '/boxes' },
  { label: 'Categories', value: formatNumber(dashboardStats.value.total_categories), to: '/categories' },
  { label: 'Vendors', value: formatNumber(dashboardStats.value.total_vendors), to: '/vendors' },
  { label: 'Published videos', value: formatNumber(dashboardStats.value.published_videos), to: '/projects' },
])

let refreshTimer = null

const loadDashboard = async () => {
  try {
    const [statsRes, catsRes, actsRes] = await Promise.all([
      dashboardService.getStats(),
      dashboardService.getCategories(),
      dashboardService.getActivities(),
    ])
    dashboardStats.value = Array.isArray(statsRes) ? statsRes[0] || {} : statsRes || {}
    categoryDistribution.value = Array.isArray(catsRes) ? catsRes : []
    recentActivity.value = Array.isArray(actsRes) ? actsRes : []
  } catch (err) {
    console.error('Failed to load dashboard:', err)
    error('Failed to load dashboard data')
  } finally {
    loading.value = false
  }
}

const syncRefreshTimer = () => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
  if (settingsStore.autoRefresh) {
    const ms = Math.max(Number(settingsStore.refreshInterval) || 30, 10) * 1000
    refreshTimer = setInterval(loadDashboard, ms)
  }
}

watch(
  () => [settingsStore.autoRefresh, settingsStore.refreshInterval],
  syncRefreshTimer
)

onMounted(async () => {
  await loadDashboard()
  syncRefreshTimer()
})

onBeforeUnmount(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
})
</script>

<style scoped>
.dashboard-page {
  width: 100%;
  max-width: none;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink-primary);
  line-height: 1.2;
}

.page-subtitle {
  font-size: 13px;
  color: var(--ink-muted);
  margin-top: 2px;
  margin-bottom: 0;
}

.kpi-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 6px;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.kpi-card:hover {
  border-color: var(--border-strong);
}

.kpi-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--ink-secondary);
}

.kpi-value {
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: var(--ink-primary);
  line-height: 1.2;
}

.kpi-meta {
  font-size: 12px;
  color: var(--ink-muted);
  margin-top: 4px;
}

.mini-stat {
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  transition: border-color 0.15s ease;
}

.mini-stat:hover {
  border-color: var(--border-strong);
}

.mini-stat-label {
  font-size: 12px;
  color: var(--ink-muted);
}

.mini-stat-value {
  font-size: 14px;
  font-weight: 600;
  color: var(--ink-primary);
}

.panel-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 6px;
}

.panel-header {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-hairline);
}

.panel-title {
  font-size: 14px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--ink-primary);
  margin: 0;
}

.panel-subtitle {
  font-size: 12px;
  color: var(--ink-muted);
  margin: 2px 0 0;
}

.cat-row {
  cursor: pointer;
  padding: 2px 4px;
  margin: -2px -4px;
  border-radius: 4px;
  transition: background-color 0.12s ease;
}

.cat-row:hover {
  background: var(--bg-canvas);
}

.cat-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--ink-primary);
}

.cat-count {
  font-size: 12px;
  font-weight: 500;
  color: var(--ink-primary);
}

.bar-track {
  width: 100%;
  height: 6px;
  background: var(--bg-subtle);
  border-radius: 3px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: var(--accent);
  border-radius: 3px;
  transition: width 0.3s ease;
}

.action-tile {
  width: 100%;
  display: flex;
  align-items: center;
  padding: 10px 12px;
  background: var(--bg-canvas);
  border: 1px solid var(--border-hairline);
  border-radius: 4px;
  font-size: 13px;
  font-weight: 500;
  color: var(--ink-primary);
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.action-tile:hover {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.activity-list {
  display: flex;
  flex-direction: column;
}

.activity-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 6px;
  border-bottom: 1px solid var(--bg-subtle);
}

.activity-row:last-child {
  border-bottom: none;
}

.activity-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--ink-primary);
  flex-shrink: 0;
}

.activity-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--ink-primary);
}

.activity-meta {
  font-size: 12px;
  color: var(--ink-muted);
}

.activity-time {
  font-size: 11px;
  color: var(--ink-muted);
}

.empty-block {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 32px 16px;
  color: var(--ink-muted);
  font-size: 13px;
}

.min-w-0 {
  min-width: 0;
}
</style>
