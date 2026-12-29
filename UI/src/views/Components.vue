<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Components"
      :subtitle="`${stockGist.total_items} tracked electronic parts and modules`"
    >
      <template #actions>
        <v-btn variant="outlined" prepend-icon="mdi-download-outline" :disabled="!stocks.length" @click="exportCsv">
          Export CSV
        </v-btn>
        <v-btn color="primary" prepend-icon="mdi-plus" @click="openAddDialog">
          Add component
        </v-btn>
      </template>
    </PageHeader>

    <v-row dense class="mb-3">
      <v-col cols="6" md="3">
        <KpiCard
          label="Total items"
          :value="stockGist.total_items"
          meta="Catalog entries"
          icon="mdi-cube-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="In stock"
          :value="stockGist.in_stock"
          meta="Available now"
          icon="mdi-check-circle-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Low stock"
          :value="stockGist.low_stock"
          meta="At or below min stock"
          icon="mdi-alert-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Out of stock"
          :value="stockGist.no_stock"
          meta="Need reorder"
          icon="mdi-close-circle-outline"
        />
      </v-col>
    </v-row>

    <DataToolbar
      v-model="searchQuery"
      placeholder="Search by name, category, or box..."
      @search="onSearch"
    />

    <v-card elevation="0">
      <SkeletonRows v-if="stockStore.loading && stocks.length === 0" :rows="8" />

      <EmptyState
        v-else-if="stocks.length === 0"
        icon="mdi-cube-outline"
        title="No components found"
        :description="searchQuery ? `No components match '${searchQuery}'.` : 'Add your first component.'"
      />

      <v-table v-else density="compact">
        <thead>
          <tr>
            <th>Component</th>
            <th class="d-none d-sm-table-cell">Category</th>
            <th class="d-none d-md-table-cell">Location</th>
            <th class="text-right">Qty</th>
            <th class="text-right d-none d-sm-table-cell">Avg Price</th>
            <th>Status</th>
            <th class="text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="item in stocks"
            :key="item.component_id ?? item.id"
            class="clickable-row"
            @click="goToDetail(item)"
          >
            <td>
              <div class="d-flex align-center ga-2">
                <div class="comp-thumb flex-shrink-0">
                  <img
                    v-if="item.filename && !failedImgs.has(item.component_id ?? item.id)"
                    :src="item.filename"
                    :alt="item.name"
                    class="comp-img"
                    @error="failedImgs.add(item.component_id ?? item.id)"
                  />
                  <v-icon v-else size="14" color="#a1a1aa">mdi-cube-outline</v-icon>
                </div>
                <span class="font-weight-medium">{{ item.name }}</span>
              </div>
            </td>
            <td class="text-medium-emphasis d-none d-sm-table-cell">{{ item.category_name || '—' }}</td>
            <td class="text-medium-emphasis d-none d-md-table-cell">{{ item.box_label || 'Unassigned' }}</td>
            <td class="text-right tabular-nums font-weight-medium">{{ item.stock }}</td>
            <td class="text-right tabular-nums d-none d-sm-table-cell">{{ formatCurrency(item.avg_unit_price) }}</td>
            <td>
              <StatusBadge :label="stockBadge(item.stock, item.min_stock_level).label" :variant="stockBadge(item.stock, item.min_stock_level).variant" dot />
            </td>
            <td class="text-right text-no-wrap" @click.stop>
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

      <div v-if="totalPages > 1" class="d-flex align-center justify-space-between px-4 py-3 border-top-hairline">
        <span class="text-caption text-medium-emphasis tabular-nums">
          Page {{ page }} of {{ totalPages }} ({{ stockStore.totalItems }} components)
        </span>
        <v-pagination
          v-model="page"
          :length="totalPages"
          density="compact"
          :total-visible="5"
          @update:model-value="loadStocks"
        />
      </div>
    </v-card>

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
          <v-select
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
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useStockStore } from '@/stores/stockStore'
import { useBoxStore } from '@/stores/boxStore'
import { useCategoryStore } from '@/stores/categoryStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import KpiCard from '@/components/ui/KpiCard.vue'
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
const failedImgs = reactive(new Set())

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

const goToDetail = (item) => {
  const id = item.component_id ?? item.id
  if (id) router.push({ name: 'ComponentDetail', params: { id } })
}

const loadStocks = (force = true) =>
  stockStore.fetchStocks(
    {
      page: page.value,
      itemsPerPage: itemsPerPage.value,
      search: searchQuery.value || '',
    },
    force
  )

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
    snackbarText.value = 'Component deleted'
    showSnackbar.value = true
    await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
  } catch (err) {
    snackbarText.value = err.message || 'Failed to delete component'
    showSnackbar.value = true
  }
}

onMounted(async () => {
  await Promise.all([
    loadStocks(true),
    stockStore.fetchStockGist(),
    categoryStore.allCategories(),
    boxStore.fetchBoxes({ page: 1, page_size: 200 }),
  ])
})
</script>

<style scoped>
.clickable-row {
  cursor: pointer;
}

.comp-thumb {
  width: 26px;
  height: 26px;
  border: 1px solid #e4e4e7;
  border-radius: 3px;
  background: #fafafa;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.comp-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.border-top-hairline {
  border-top: 1px solid #e4e4e7;
}
</style>
