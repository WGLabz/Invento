<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Components"
      subtitle="Tracked electronic parts and modules"
    >
      <template #actions>
        <v-btn variant="outlined" size="small" prepend-icon="mdi-download-outline" :disabled="!stocks.length" @click="exportCsv">
          Export CSV
        </v-btn>
        <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openAddDialog">
          Add component
        </v-btn>
      </template>
    </PageHeader>

    <div class="inline-stats mb-3">
      <span class="inline-stat">
        <strong class="font-mono">{{ stockGist.total_items }}</strong> total
      </span>
      <span class="inline-sep" />
      <span class="inline-stat">
        <strong class="font-mono text-success">{{ stockGist.in_stock }}</strong> in stock
      </span>
      <span class="inline-sep" />
      <span class="inline-stat">
        <strong class="font-mono text-warning">{{ stockGist.low_stock }}</strong> low stock
      </span>
      <span class="inline-sep" />
      <span class="inline-stat">
        <strong class="font-mono text-error">{{ stockGist.no_stock }}</strong> out of stock
      </span>
    </div>

    <DataToolbar
      v-model="searchQuery"
      placeholder="Search by name, category, or box..."
      @search="onSearch"
    >
      <template #filters>
        <v-autocomplete
          v-model="stockStatusFilter"
          :items="statusFilterOptions"
          item-title="title"
          item-value="value"
          placeholder="All statuses"
          clearable
          variant="outlined"
          density="compact"
          hide-details
          style="min-width: 150px; background: var(--bg-surface)"
          @update:model-value="onSearch"
        />
      </template>
    </DataToolbar>

    <div v-if="selectedIds.size > 0" class="bulk-bar mb-2">
      <span class="text-caption font-weight-medium">
        <strong class="font-mono">{{ selectedIds.size }}</strong> selected
      </span>
      <div class="d-flex align-center ga-2">
        <v-autocomplete
          v-model="bulkBoxId"
          :items="boxStore.boxes"
          item-title="box_label"
          item-value="box_id"
          placeholder="Move to box..."
          density="compact"
          variant="outlined"
          hide-details
          style="width: 180px; background: var(--bg-surface)"
        />
        <v-btn size="x-small" color="primary" :disabled="!bulkBoxId" :loading="bulkBusy" @click="bulkMoveToBox">
          Move
        </v-btn>
        <v-btn size="x-small" variant="outlined" prepend-icon="mdi-download-outline" @click="exportSelectedCsv">
          Export
        </v-btn>
        <v-btn size="x-small" variant="outlined" color="error" prepend-icon="mdi-delete-outline" :loading="bulkBusy" @click="bulkDeleteSelected">
          Delete
        </v-btn>
        <v-btn size="x-small" variant="text" @click="selectedIds.clear()">Clear</v-btn>
      </div>
    </div>

    <div class="comp-split" :class="{ 'comp-split--open': !!inspectedItem }">
      <v-card elevation="0" class="comp-split__table min-w-0">
        <SkeletonRows v-if="stockStore.loading && stocks.length === 0" :rows="8" />

        <EmptyState
          v-else-if="stocks.length === 0"
          icon="mdi-cube-outline"
          title="No components found"
          :description="searchQuery ? `No components match '${searchQuery}'.` : 'Add your first component.'"
        />

        <v-table v-else density="compact" class="comp-table">
          <thead>
            <tr>
              <th style="width: 34px" @click.stop>
                <v-checkbox-btn
                  :model-value="allPageSelected"
                  :indeterminate="somePageSelected && !allPageSelected"
                  density="compact"
                  hide-details
                  aria-label="Select all components on page"
                  @update:model-value="toggleSelectAll"
                />
              </th>
              <th class="sortable-th" @click="toggleSort('name')">
                Component <v-icon size="12" class="sort-icon">{{ sortIcon('name') }}</v-icon>
              </th>
              <th class="sortable-th d-none d-sm-table-cell" :class="{ 'd-xl-table-cell d-none': !!inspectedItem }" @click="toggleSort('category_name')">
                Category <v-icon size="12" class="sort-icon">{{ sortIcon('category_name') }}</v-icon>
              </th>
              <th v-if="!inspectedItem" class="d-none d-md-table-cell">Location</th>
              <th class="sortable-th text-right" @click="toggleSort('stock')">
                Qty <v-icon size="12" class="sort-icon">{{ sortIcon('stock') }}</v-icon>
              </th>
              <th v-if="!inspectedItem" class="sortable-th text-right d-none d-sm-table-cell" @click="toggleSort('avg_unit_price')">
                Avg Price <v-icon size="12" class="sort-icon">{{ sortIcon('avg_unit_price') }}</v-icon>
              </th>
              <th>Status</th>
              <th v-if="!inspectedItem" class="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in sortedStocks"
              :key="item.component_id ?? item.id"
              class="clickable-row"
              :class="{ 'selected-row': inspectedId === (item.component_id ?? item.id) }"
              @click="selectComponent(item)"
            >
              <td style="width: 34px" @click.stop>
                <v-checkbox-btn
                  :model-value="selectedIds.has(item.component_id ?? item.id)"
                  density="compact"
                  hide-details
                  :aria-label="`Select ${item.name}`"
                  @update:model-value="toggleSelect(item.component_id ?? item.id)"
                />
              </td>
              <td class="comp-name-cell">
                <div class="d-flex align-center ga-2 min-w-0">
                  <div class="comp-thumb flex-shrink-0">
                    <img
                      v-if="item.filename && !failedImgs.has(item.component_id ?? item.id)"
                      :src="item.filename"
                      :alt="item.name"
                      class="comp-img"
                      @error="failedImgs.add(item.component_id ?? item.id)"
                    />
                    <v-icon v-else size="14" color="grey">mdi-cube-outline</v-icon>
                  </div>
                  <span class="font-weight-medium text-truncate" :title="item.name">{{ item.name }}</span>
                </div>
              </td>
              <td class="text-medium-emphasis d-none d-sm-table-cell text-truncate" :class="{ 'd-xl-table-cell d-none': !!inspectedItem }">{{ item.category_name || '—' }}</td>
              <td v-if="!inspectedItem" class="text-medium-emphasis d-none d-md-table-cell text-truncate">{{ item.box_label || 'Unassigned' }}</td>
              <td class="text-right font-mono font-weight-medium">{{ item.stock }}</td>
              <td v-if="!inspectedItem" class="text-right font-mono d-none d-sm-table-cell">{{ formatCurrency(item.avg_unit_price) }}</td>
              <td>
                <StatusBadge :label="stockBadge(item.stock, item.min_stock_level).label" :variant="stockBadge(item.stock, item.min_stock_level).variant" dot />
              </td>
              <td v-if="!inspectedItem" class="text-right text-no-wrap row-actions" @click.stop>
                <v-btn
                  size="x-small"
                  variant="text"
                  icon="mdi-plus-box-outline"
                  :aria-label="`Restock ${item.name}`"
                  title="Quick restock"
                  @click="openQuickRestock(item)"
                />
                <v-btn
                  size="x-small"
                  variant="text"
                  icon="mdi-minus-box-outline"
                  :aria-label="`Consume ${item.name}`"
                  title="Use for project / general"
                  @click="openQuickConsume(item)"
                />
                <v-btn
                  size="x-small"
                  variant="text"
                  icon="mdi-pencil-outline"
                  :aria-label="`Edit ${item.name}`"
                  title="Edit"
                  @click="openEditDialog(item)"
                />
                <v-btn
                  size="x-small"
                  variant="text"
                  icon="mdi-delete-outline"
                  :aria-label="`Delete ${item.name}`"
                  title="Delete"
                  @click="openDeleteDialog(item)"
                />
              </td>
            </tr>
          </tbody>
        </v-table>

        <div class="d-flex align-center justify-space-between flex-wrap ga-2 px-3 py-2 border-top-hairline">
          <div class="d-flex align-center ga-2">
            <span class="text-caption text-medium-emphasis tabular-nums">
              {{ stockStore.totalItems }} total · Page {{ page }} of {{ totalPages }}
            </span>
            <v-autocomplete
              :model-value="itemsPerPage"
              :items="[10, 25, 50, 100]"
              density="compact"
              variant="outlined"
              hide-details
              style="width: 82px"
              aria-label="Rows per page"
              @update:model-value="onPageSizeChange"
            />
          </div>
          <v-pagination
            v-if="totalPages > 1"
            v-model="page"
            :length="totalPages"
            density="compact"
            :total-visible="5"
            @update:model-value="loadStocks"
          />
        </div>
      </v-card>

      <v-card v-if="inspectedItem" elevation="0" class="comp-inspector">
        <div class="d-flex align-start justify-space-between ga-2 px-3 py-2 border-bottom-hairline">
          <div class="d-flex align-center ga-2 min-w-0">
            <div class="comp-thumb comp-thumb--lg flex-shrink-0">
              <img
                v-if="inspectedItem.filename && !failedImgs.has(inspectedId)"
                :src="inspectedItem.filename"
                :alt="inspectedItem.name"
                class="comp-img"
                @error="failedImgs.add(inspectedId)"
              />
              <v-icon v-else size="18" color="grey">mdi-cube-outline</v-icon>
            </div>
            <div class="min-w-0">
              <div class="inspector-title" :title="inspectedItem.name">{{ inspectedItem.name }}</div>
              <StatusBadge
                :label="stockBadge(inspectedItem.stock, inspectedItem.min_stock_level).label"
                :variant="stockBadge(inspectedItem.stock, inspectedItem.min_stock_level).variant"
                dot
              />
            </div>
          </div>
          <v-btn
            size="x-small"
            variant="text"
            icon="mdi-close"
            aria-label="Close details"
            title="Close (Esc)"
            @click="inspectedItem = null"
          />
        </div>

        <div class="pa-3 d-flex flex-column ga-3">
          <div class="inspector-metrics">
            <div>
              <div class="inspector-label">Stock</div>
              <div class="inspector-stock-val tabular-nums">{{ inspectedItem.stock }}</div>
            </div>
            <div>
              <div class="inspector-label">Avg price</div>
              <div class="inspector-meta-val tabular-nums">{{ formatCurrency(inspectedItem.avg_unit_price) }}</div>
            </div>
            <div class="text-right">
              <div class="inspector-label">Total value</div>
              <div class="inspector-meta-val tabular-nums">
                {{ formatCurrency(Number(inspectedItem.stock || 0) * Number(inspectedItem.avg_unit_price || 0)) }}
              </div>
            </div>
          </div>

          <div class="d-flex align-center ga-2">
            <v-btn size="small" color="primary" prepend-icon="mdi-plus" class="flex-1-1 inspector-action-btn" @click="openQuickRestock(inspectedItem)">
              Restock
            </v-btn>
            <v-btn size="small" variant="outlined" prepend-icon="mdi-minus" class="flex-1-1 inspector-action-btn" @click="openQuickConsume(inspectedItem)">
              Use
            </v-btn>
            <v-btn size="small" variant="outlined" color="primary" icon="mdi-pencil-outline" class="inspector-icon-btn" :aria-label="`Edit ${inspectedItem.name}`" title="Edit" @click="openEditDialog(inspectedItem)" />
            <v-btn size="small" variant="outlined" color="error" icon="mdi-delete-outline" class="inspector-icon-btn" :aria-label="`Delete ${inspectedItem.name}`" title="Delete" @click="openDeleteDialog(inspectedItem)" />
          </div>

          <div class="inspector-kv">
            <div class="inspector-kv-row">
              <span>Location</span>
              <span class="font-weight-medium text-truncate">{{ inspectedItem.box_label || 'Unassigned' }}</span>
            </div>
            <div class="inspector-kv-row">
              <span>Category</span>
              <span class="font-weight-medium text-truncate">{{ inspectedItem.category_name || '—' }}</span>
            </div>
            <div class="inspector-kv-row">
              <span>Min stock</span>
              <span class="tabular-nums font-weight-medium">{{ inspectedItem.min_stock_level ?? 1 }}</span>
            </div>
          </div>

          <div class="inspector-section">
            <div class="inspector-label mb-1">Recent purchases</div>
            <div v-if="inspectorLoading" class="text-caption text-medium-emphasis py-1">Loading...</div>
            <div v-else-if="inspectedPurchases.length === 0" class="text-caption text-medium-emphasis py-1">No purchase history</div>
            <div v-else class="inspector-list">
              <div v-for="(p, idx) in inspectedPurchases.slice(0, 4)" :key="p.order_part_id ?? idx" class="inspector-list-row">
                <div class="min-w-0">
                  <div class="text-truncate font-weight-medium">{{ p.vendor_name || `Order #${p.order_id}` }}</div>
                  <div class="text-caption text-medium-emphasis tabular-nums">{{ formatShortDate(p.order_date) }}</div>
                </div>
                <span class="tabular-nums text-no-wrap">{{ p.quantity_ordered }} × {{ formatCurrency(p.unit_cost) }}</span>
              </div>
            </div>
          </div>

          <div class="inspector-section">
            <div class="inspector-label mb-1">Project usage</div>
            <div v-if="inspectorLoading" class="text-caption text-medium-emphasis py-1">Loading...</div>
            <div v-else-if="inspectedUsage.length === 0" class="text-caption text-medium-emphasis py-1">Not used in projects</div>
            <div v-else class="inspector-list">
              <div v-for="(u, idx) in inspectedUsage.slice(0, 4)" :key="u.project_id ?? idx" class="inspector-list-row">
                <router-link :to="`/projects/${u.project_id}`" class="inspector-link text-truncate">
                  {{ u.project_name }}
                </router-link>
                <span class="tabular-nums text-no-wrap">{{ u.quantity_used }} used</span>
              </div>
            </div>
          </div>

          <v-btn
            block
            size="small"
            variant="outlined"
            append-icon="mdi-open-in-new"
            @click="goToDetail(inspectedItem)"
          >
            Open full page
          </v-btn>
        </div>
      </v-card>
    </div>

    <ComponentFormDialog
      v-model="formDialog"
      :component-item="selectedComponent"
      :categories="categoryStore.categories"
      :boxes="boxStore.boxes"
      @success="handleSaved"
      @category-added="handleCategoryAdded"
      @box-added="handleBoxAdded"
    />
    <DeleteConfirmDialog
      v-model="deleteDialog"
      :item-name="selectedComponent?.name"
      item-type="component"
      @confirm="confirmDelete"
    />
    <DeleteConfirmDialog
      v-model="bulkDeleteDialog"
      :item-name="`${selectedIds.size} selected component(s)`"
      item-type="components"
      @confirm="confirmBulkDelete"
    />

    <v-dialog v-model="restockDialog" max-width="360">
      <v-card class="pa-4">
        <div class="text-subtitle-2 font-weight-bold mb-1">Quick restock</div>
        <div class="text-caption text-medium-emphasis mb-3">{{ activeItem?.name }} (current: {{ activeItem?.stock ?? 0 }})</div>
        <v-form @submit.prevent="submitRestock">
          <v-text-field
            v-model.number="restockQty"
            type="number"
            min="1"
            label="Quantity to add"
            autofocus
            class="mb-2"
            hide-details
          />
          <v-text-field
            v-model.number="restockUnitCost"
            type="number"
            min="0"
            step="0.01"
            label="Unit cost (optional)"
            class="mb-3"
            hide-details
          />
          <div class="d-flex justify-end ga-2">
            <v-btn variant="outlined" size="small" @click="restockDialog = false">Cancel</v-btn>
            <v-btn color="primary" size="small" type="submit" :loading="quickSaving">Add stock</v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>

    <v-dialog v-model="consumeDialog" max-width="380">
      <v-card class="pa-4">
        <div class="text-subtitle-2 font-weight-bold mb-1">Consume component</div>
        <div class="text-caption text-medium-emphasis mb-3">{{ activeItem?.name }} (in stock: {{ activeItem?.stock ?? 0 }})</div>
        <v-form @submit.prevent="submitConsume">
          <v-autocomplete
            v-model="consumeTarget"
            :items="consumeTargets"
            item-title="title"
            item-value="value"
            label="Use for"
            class="mb-2"
            hide-details
          />
          <v-text-field
            v-model.number="consumeQty"
            type="number"
            min="1"
            label="Quantity used"
            autofocus
            class="mb-2"
            hide-details
          />
          <v-text-field
            v-if="consumeTarget === 'general'"
            v-model="consumePurpose"
            label="Purpose (optional)"
            class="mb-2"
            hide-details
          />
          <v-alert v-if="consumeQty > (activeItem?.stock ?? 0)" type="warning" variant="tonal" density="compact" class="mb-3">
            Quantity exceeds current stock ({{ activeItem?.stock ?? 0 }}).
          </v-alert>
          <div class="d-flex justify-end ga-2 mt-2">
            <v-btn variant="outlined" size="small" @click="consumeDialog = false">Cancel</v-btn>
            <v-btn color="primary" size="small" type="submit" :loading="quickSaving">Log usage</v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>

    <v-snackbar v-model="showSnackbar" color="primary" :timeout="5000" location="bottom right">
      <span>{{ snackbarText }}</span>
      <template v-if="undoAction" #actions>
        <v-btn variant="text" size="small" @click="runUndo">Undo</v-btn>
      </template>
    </v-snackbar>
  </v-container>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useStockStore } from '@/stores/stockStore'
import { useBoxStore } from '@/stores/boxStore'
import { useCategoryStore } from '@/stores/categoryStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import DataToolbar from '@/components/ui/DataToolbar.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonRows from '@/components/ui/SkeletonRows.vue'
import { exportToCsv } from '@/utils/exportCsv'
import apiClient from '@/api/config'
import stockService from '@/api/services/stockService'
import orderService from '@/api/services/orderService'
import projectService from '@/api/services/projectService'
import { useProjectStore } from '@/stores/projectStore'
import ComponentFormDialog from '@/components/dialogs/ComponentFormDialog.vue'
import DeleteConfirmDialog from '@/components/dialogs/DeleteConfirmDialog.vue'

const router = useRouter()
const route = useRoute()
const stockStore = useStockStore()
const boxStore = useBoxStore()
const categoryStore = useCategoryStore()
const projectStore = useProjectStore()

const restockDialog = ref(false)
const consumeDialog = ref(false)
const activeItem = ref(null)
const quickSaving = ref(false)
const restockQty = ref(1)
const restockUnitCost = ref(0)
const consumeQty = ref(1)
const consumeTarget = ref(localStorage.getItem('invento_last_consume_target') || 'general')
const consumePurpose = ref('')

const consumeTargets = computed(() => [
  { title: 'General usage', value: 'general' },
  ...(projectStore.projects || []).map((p) => ({
    title: p.project_name,
    value: `project:${p.project_id}`,
  })),
])

import { useSettingsStore } from '@/stores/settingsStore'

const page = ref(1)
const settingsStore = useSettingsStore()
const itemsPerPage = computed(() => settingsStore.itemsPerPage || 25)
const searchQuery = ref('')
const stockStatusFilter = ref(null)
const statusFilterOptions = [
  { title: 'In Stock', value: 'in_stock' },
  { title: 'Low Stock', value: 'low_stock' },
  { title: 'No Stock', value: 'no_stock' },
]
const failedImgs = reactive(new Set())
const selectedIds = reactive(new Set())
const bulkBoxId = ref(null)
const bulkBusy = ref(false)
const bulkDeleteDialog = ref(false)

const allPageSelected = computed(() =>
  sortedStocks.value.length > 0 &&
  sortedStocks.value.every((s) => selectedIds.has(s.component_id ?? s.id))
)
const somePageSelected = computed(() =>
  sortedStocks.value.some((s) => selectedIds.has(s.component_id ?? s.id))
)

const toggleSelect = (id) => {
  if (selectedIds.has(id)) selectedIds.delete(id)
  else selectedIds.add(id)
}

const toggleSelectAll = (checked) => {
  for (const s of sortedStocks.value) {
    const id = s.component_id ?? s.id
    if (checked) selectedIds.add(id)
    else selectedIds.delete(id)
  }
}

const exportSelectedCsv = () => {
  const chosen = stocks.value.filter((s) => selectedIds.has(s.component_id ?? s.id))
  exportToCsv('invento-components-selected.csv', chosen, [
    { key: 'component_id', label: 'ID' },
    { key: 'name', label: 'Name' },
    { key: 'category_name', label: 'Category' },
    { key: 'box_label', label: 'Location' },
    { key: 'stock', label: 'Qty' },
    { key: 'avg_unit_price', label: 'Avg Price' },
    { key: 'status', label: 'Status' },
  ])
}

const bulkMoveToBox = async () => {
  if (!bulkBoxId.value || !selectedIds.size) return
  bulkBusy.value = true
  try {
    const ids = [...selectedIds]
    await Promise.all(ids.map((id) => stockService.updateComponent(id, { box_id: bulkBoxId.value })))
    selectedIds.clear()
    bulkBoxId.value = null
    notify(`Moved ${ids.length} component(s)`)
    await loadStocks(true)
  } catch (err) {
    notify(err?.response?.data?.detail || err?.message || 'Failed to move components')
  } finally {
    bulkBusy.value = false
  }
}

const bulkDeleteSelected = () => {
  if (!selectedIds.size) return
  bulkDeleteDialog.value = true
}

const confirmBulkDelete = async () => {
  if (!selectedIds.size) return
  const ids = [...selectedIds]
  bulkDeleteDialog.value = false
  bulkBusy.value = true
  try {
    await Promise.all(ids.map((id) => stockStore.deleteStock(id)))
    if (ids.includes(inspectedId.value)) inspectedItem.value = null
    selectedIds.clear()
    notify(`Deleted ${ids.length} component(s)`)
    await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
  } catch (err) {
    notify(err?.response?.data?.detail || err?.message || 'Failed to delete components')
  } finally {
    bulkBusy.value = false
  }
}

const formDialog = ref(false)
const formMode = ref('add')
const deleteDialog = ref(false)
const selectedComponent = ref(null)
const showSnackbar = ref(false)
const snackbarText = ref('')
const undoAction = ref(null)

const notify = (text, undoFn = null) => {
  snackbarText.value = text
  undoAction.value = undoFn
  showSnackbar.value = true
}

const runUndo = async () => {
  const fn = undoAction.value
  undoAction.value = null
  showSnackbar.value = false
  if (!fn) return
  try {
    await fn()
    await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
    notify('Action undone')
  } catch (err) {
    notify(err?.response?.data?.detail || err?.message || 'Failed to undo')
  }
}

const stocks = computed(() => stockStore.stocks)
const sortKey = ref('name')
const sortDir = ref('asc')

const toggleSort = (key) => {
  if (sortKey.value === key) {
    sortDir.value = sortDir.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortKey.value = key
    sortDir.value = key === 'stock' || key === 'avg_unit_price' ? 'desc' : 'asc'
  }
}

const sortIcon = (key) => {
  if (sortKey.value !== key) return 'mdi-unfold-more-horizontal'
  return sortDir.value === 'asc' ? 'mdi-arrow-up' : 'mdi-arrow-down'
}

const sortedStocks = computed(() => {
  const list = [...stocks.value]
  const k = sortKey.value
  const dir = sortDir.value === 'asc' ? 1 : -1
  return list.sort((a, b) => {
    if (k === 'stock' || k === 'avg_unit_price') {
      return ((Number(a[k]) || 0) - (Number(b[k]) || 0)) * dir
    }
    return String(a[k] || '').localeCompare(String(b[k] || '')) * dir
  })
})
const stockGist = computed(() => stockStore.stockGist || { total_items: 0, in_stock: 0, low_stock: 0, no_stock: 0 })
const totalPages = computed(() => Math.max(1, Math.ceil((stockStore.totalItems || 0) / itemsPerPage.value)))

const stockBadge = (stock, minStockLevel = 1) => {
  const qty = Number(stock || 0)
  const min = Number(minStockLevel ?? 1)
  if (qty <= 0) return { label: 'No Stock', variant: 'error' }
  if (qty <= min) return { label: 'Low Stock', variant: 'warning' }
  return { label: 'In Stock', variant: 'success' }
}

const formatCurrency = (val) =>
  `₹${new Intl.NumberFormat('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(val || 0))}`

const exportCsv = () =>
  exportToCsv('invento-components.csv', stocks.value, [
    { key: 'component_id', label: 'ID' },
    { key: 'name', label: 'Name' },
    { key: 'category_name', label: 'Category' },
    { key: 'box_label', label: 'Location' },
    { key: 'stock', label: 'Qty' },
    { key: 'avg_unit_price', label: 'Avg Price' },
    { key: 'status', label: 'Status' },
  ])

const inspectedItem = ref(null)
const inspectedId = computed(() => inspectedItem.value?.component_id ?? inspectedItem.value?.id ?? null)
const inspectedPurchases = ref([])
const inspectedUsage = ref([])
const inspectorLoading = ref(false)
let inspectorSeq = 0

const formatShortDate = (d) =>
  d ? new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—'

const loadInspectorDetails = async (id) => {
  const seq = ++inspectorSeq
  inspectorLoading.value = true
  inspectedPurchases.value = []
  inspectedUsage.value = []
  try {
    const [purchasesRes, usageRes] = await Promise.all([
      stockService.getPurchaseHistory(id),
      stockService.getProjectUsage(id),
    ])
    if (seq !== inspectorSeq) return
    inspectedPurchases.value = Array.isArray(purchasesRes?.items) ? purchasesRes.items : []
    inspectedUsage.value = Array.isArray(usageRes) ? usageRes : []
  } catch {
    if (seq === inspectorSeq) {
      inspectedPurchases.value = []
      inspectedUsage.value = []
    }
  } finally {
    if (seq === inspectorSeq) inspectorLoading.value = false
  }
}

const syncInspected = () => {
  if (!inspectedId.value) return
  const updated = stocks.value.find((s) => (s.component_id ?? s.id) === inspectedId.value)
  if (updated) inspectedItem.value = updated
}

const selectComponent = (item) => {
  const id = item.component_id ?? item.id
  if (inspectedId.value === id) {
    inspectedItem.value = null
    return
  }
  inspectedItem.value = item
  loadInspectorDetails(id)
}

const goToDetail = (item) => {
  const id = item.component_id ?? item.id
  if (id) router.push({ name: 'ComponentDetail', params: { id } })
}

const onPageSizeChange = (val) => {
  if (!val) return
  settingsStore.setItemsPerPage(Number(val))
  page.value = 1
  loadStocks(true)
}

const loadStocks = async (force = true) => {
  await stockStore.fetchStocks(
    {
      page: page.value,
      itemsPerPage: itemsPerPage.value,
      search: searchQuery.value || '',
      ...(stockStatusFilter.value ? { stock_status: stockStatusFilter.value } : {}),
    },
    force
  )
  syncInspected()
}

const onSearch = () => {
  page.value = 1
  loadStocks(true)
}

const openAddDialog = () => {
  selectedComponent.value = null
  formMode.value = 'add'
  formDialog.value = true
}

const openEditDialog = (item) => {
  selectedComponent.value = item
  formMode.value = 'edit'
  formDialog.value = true
}

const openDeleteDialog = (item) => {
  selectedComponent.value = item
  deleteDialog.value = true
}

const handleCategoryAdded = async () => {
  await categoryStore.allCategories()
}

const handleBoxAdded = async () => {
  await boxStore.fetchBoxes({ page: 1, page_size: 200 })
}

const handleSaved = async ({ data, isEdit, id }) => {
  try {
    if (isEdit && id) {
      const payload = { ...data }
      if (payload.image_content) {
        payload.image_content_base64 = payload.image_content
        delete payload.image_content
      }
      await stockService.updateComponent(id, payload)
      snackbarText.value = 'Component updated'
    } else {
      await stockService.createComponent(data)
      snackbarText.value = 'Component added'
    }
    showSnackbar.value = true
    await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
  } catch (err) {
    snackbarText.value = err?.response?.data?.detail || err?.message || 'Failed to save component'
    showSnackbar.value = true
  }
}

const openQuickRestock = (item) => {
  activeItem.value = item
  restockQty.value = 1
  restockUnitCost.value = Number(item.avg_unit_price || 0)
  restockDialog.value = true
}

const submitRestock = async () => {
  const id = activeItem.value?.component_id ?? activeItem.value?.id
  if (!id || restockQty.value < 1) return
  const qty = Math.floor(restockQty.value)
  const name = activeItem.value.name
  quickSaving.value = true
  try {
    const created = await orderService.createOrder({
      order_date: new Date().toISOString().slice(0, 10),
      status: 'Delivered',
      parts: [{
        component_id: id,
        quantity_ordered: qty,
        unit_cost: Number(restockUnitCost.value || 0),
      }],
    })
    restockDialog.value = false
    const orderId = created?.order_id
    notify(
      `Added +${qty} to ${name}`,
      orderId ? () => orderService.deleteOrder(orderId) : null
    )
    await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
  } catch (err) {
    notify(err?.response?.data?.detail || err?.message || 'Failed to add stock')
  } finally {
    quickSaving.value = false
  }
}

const openQuickConsume = async (item) => {
  activeItem.value = item
  consumeQty.value = 1
  consumePurpose.value = ''
  if (!projectStore.projects?.length) {
    await projectStore.fetchProjects({ page: 1, page_size: 100 })
  }
  consumeDialog.value = true
}

const submitConsume = async () => {
  const id = activeItem.value?.component_id ?? activeItem.value?.id
  if (!id || consumeQty.value < 1) return
  const qty = Math.floor(consumeQty.value)
  quickSaving.value = true
  try {
    localStorage.setItem('invento_last_consume_target', consumeTarget.value)
    if (consumeTarget.value === 'general') {
      const created = await stockService.addGeneralUsage(id, {
        quantity_used: qty,
        purpose: consumePurpose.value || null,
      })
      const usageId = created?.usage_id
      notify(
        `Logged -${qty} general usage`,
        usageId ? () => apiClient.delete(`/components/${id}/general-usage/${usageId}`) : null
      )
    } else {
      const projectId = Number(consumeTarget.value.replace('project:', ''))
      const updated = await projectService.addComponentToProject(projectId, id, qty)
      const prevQty = (updated?.quantity_used || qty) - qty
      notify(
        `Consumed -${qty} for project`,
        () => prevQty > 0
          ? apiClient.patch(`/projects/${projectId}/components/${id}`, null, { params: { quantity_used: prevQty } })
          : apiClient.delete(`/projects/${projectId}/components/${id}`)
      )
    }
    consumeDialog.value = false
    await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
  } catch (err) {
    notify(err?.response?.data?.detail || err?.message || 'Failed to log usage')
  } finally {
    quickSaving.value = false
  }
}

const confirmDelete = async () => {
  const id = selectedComponent.value?.component_id ?? selectedComponent.value?.id
  if (!id) return
  try {
    await stockStore.deleteStock(id)
    deleteDialog.value = false
    if (inspectedId.value === id) inspectedItem.value = null
    snackbarText.value = 'Component deleted'
    showSnackbar.value = true
    await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
  } catch (err) {
    snackbarText.value = err.message || 'Failed to delete component'
    showSnackbar.value = true
  }
}

const onKeydown = (e) => {
  const inModal = restockDialog.value || consumeDialog.value || formDialog.value || deleteDialog.value
  if (inModal) return
  if (e.key === 'Escape' && inspectedItem.value) {
    inspectedItem.value = null
  } else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && inspectedItem.value && sortedStocks.value.length) {
    const tag = document.activeElement?.tagName
    if (tag === 'INPUT' || tag === 'TEXTAREA') return
    e.preventDefault()
    const idx = sortedStocks.value.findIndex((s) => (s.component_id ?? s.id) === inspectedId.value)
    const nextIdx = e.key === 'ArrowDown'
      ? Math.min(idx + 1, sortedStocks.value.length - 1)
      : Math.max(idx - 1, 0)
    const next = sortedStocks.value[nextIdx]
    if (next && (next.component_id ?? next.id) !== inspectedId.value) {
      inspectedItem.value = next
      loadInspectorDetails(next.component_id ?? next.id)
    }
  }
}

onMounted(async () => {
  if (typeof route.query.search === 'string' && route.query.search.trim()) {
    searchQuery.value = route.query.search.trim()
  }
  window.addEventListener('keydown', onKeydown)
  await Promise.all([
    loadStocks(true),
    stockStore.fetchStockGist(),
    categoryStore.allCategories(),
    boxStore.fetchBoxes({ page: 1, page_size: 200 }),
  ])
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.comp-split {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
  align-items: start;
}

.comp-split--open {
  grid-template-columns: minmax(0, 1fr) 316px;
}

.comp-table :deep(table) {
  table-layout: auto;
}

.comp-name-cell {
  max-width: 380px;
}

@media (max-width: 1024px) {
  .comp-split--open {
    grid-template-columns: minmax(0, 1fr);
  }
}

.min-w-0 {
  min-width: 0;
}

.clickable-row {
  cursor: pointer;
}

.bulk-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  padding: 6px 12px;
  background: var(--accent-soft);
  border: 1px solid var(--accent);
  border-radius: 5px;
}

.sortable-th {
  cursor: pointer;
  user-select: none;
  white-space: nowrap;
}

.sortable-th:hover {
  color: var(--ink-primary) !important;
}

.sort-icon {
  opacity: 0.65;
  vertical-align: middle;
}

.row-actions {
  opacity: 0.25;
  transition: opacity 0.12s ease;
}

.clickable-row:hover .row-actions,
.selected-row .row-actions {
  opacity: 1;
}

.selected-row {
  background: var(--accent-soft) !important;
  box-shadow: inset 3px 0 0 var(--accent);
}

.comp-thumb {
  width: 26px;
  height: 26px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  padding: 1px;
}

.comp-thumb--lg {
  width: 38px;
  height: 38px;
}

.comp-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.comp-inspector {
  position: sticky;
  top: 56px;
}

.inspector-title {
  font-size: 13px;
  font-weight: 600;
  line-height: 1.25;
  color: var(--ink-primary);
  margin-bottom: 3px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.inspector-metrics {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: start;
  gap: 12px;
  padding: 10px 12px;
  background: var(--bg-canvas);
  border: 1px solid var(--border-hairline);
  border-radius: 4px;
}

.inspector-label {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
  margin-bottom: 2px;
}

.inspector-stock-val {
  font-size: 20px;
  font-weight: 700;
  line-height: 1.1;
  color: var(--ink-primary);
}

.inspector-meta-val {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.25;
  color: var(--ink-primary);
}

.inspector-action-btn {
  height: 28px !important;
}

.inspector-icon-btn {
  width: 28px !important;
  height: 28px !important;
  min-width: 28px !important;
}

.inspector-kv {
  border-top: 1px solid var(--border-hairline);
  border-bottom: 1px solid var(--border-hairline);
}

.inspector-kv-row {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: 5px 0;
  font-size: 12px;
  color: var(--ink-secondary);
}

.inspector-kv-row + .inspector-kv-row {
  border-top: 1px solid var(--bg-subtle);
}

.inspector-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.inspector-list-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  padding: 5px 8px;
  border: 1px solid var(--border-hairline);
  border-radius: 4px;
  background: var(--bg-canvas);
}

.inspector-link {
  color: var(--ink-primary);
  text-decoration: none;
  font-weight: 500;
}

.inspector-link:hover {
  text-decoration: underline;
}

.border-top-hairline {
  border-top: 1px solid var(--border-hairline);
}

.border-bottom-hairline {
  border-bottom: 1px solid var(--border-hairline);
}
</style>
