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

    <v-row dense class="mb-5">
      <v-col cols="6" md="3">
        <KpiCard
          label="Total items"
          :value="stockGist.total_items"
          meta="Catalog entries"
          icon="mdi-cube-outline"
          :active="stockFilter === null"
          to="/components"
          @click="setStockFilter(null)"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="In stock"
          :value="stockGist.in_stock"
          meta="Available now"
          icon="mdi-check-circle-outline"
          :active="stockFilter === 'in_stock'"
          to="/components"
          @click="setStockFilter('in_stock')"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Low stock"
          :value="stockGist.low_stock"
          meta="Below 10 units"
          icon="mdi-alert-outline"
          :active="stockFilter === 'low_stock'"
          to="/components"
          @click="setStockFilter('low_stock')"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Out of stock"
          :value="stockGist.no_stock"
          meta="Need reorder"
          icon="mdi-close-circle-outline"
          :active="stockFilter === 'no_stock'"
          to="/components"
          @click="setStockFilter('no_stock')"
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

      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th>Component</th>
            <th>Category</th>
            <th>Location</th>
            <th class="text-right">Qty</th>
            <th class="text-right">Avg Price</th>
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
              <div class="d-flex align-center ga-3">
                <div class="comp-thumb flex-shrink-0">
                  <img
                    v-if="item.filename && !failedImgs.has(item.component_id ?? item.id)"
                    :src="item.filename"
                    :alt="item.name"
                    class="comp-img"
                    @error="failedImgs.add(item.component_id ?? item.id)"
                  />
                  <v-icon v-else size="16" color="#a1a1aa">mdi-cube-outline</v-icon>
                </div>
                <span class="font-weight-medium">{{ item.name }}</span>
              </div>
            </td>
            <td class="text-medium-emphasis">{{ item.category_name || '—' }}</td>
            <td class="text-medium-emphasis">{{ item.box_label || 'Unassigned' }}</td>
            <td class="text-right tabular-nums font-weight-medium">{{ item.stock }}</td>
            <td class="text-right tabular-nums">{{ formatCurrency(item.avg_unit_price) }}</td>
            <td>
              <StatusBadge :label="item.status || (item.stock > 0 ? 'In Stock' : 'No Stock')" dot />
            </td>
            <td class="text-right" @click.stop>
              <v-btn size="x-small" variant="text" icon="mdi-pencil-outline" @click="openEditDialog(item)" />
              <v-btn size="x-small" variant="text" icon="mdi-delete-outline" @click="openDeleteDialog(item)" />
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
      :component="selectedComponent"
      :mode="formMode"
      :categories="categoryStore.categories"
      :boxes="boxStore.boxes"
      @saved="handleSaved"
    />
    <DeleteConfirmDialog
      v-model="deleteDialog"
      :item-name="selectedComponent?.name"
      item-type="component"
      @confirm="confirmDelete"
    />

    <v-snackbar v-model="showSnackbar" color="primary" :timeout="3000" location="bottom right">
      {{ snackbarText }}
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
import ComponentFormDialog from '@/components/dialogs/ComponentFormDialog.vue'
import DeleteConfirmDialog from '@/components/dialogs/DeleteConfirmDialog.vue'

const router = useRouter()
const stockStore = useStockStore()
const boxStore = useBoxStore()
const categoryStore = useCategoryStore()

const page = ref(1)
const itemsPerPage = 15
const searchQuery = ref('')
const stockFilter = ref(null)
const failedImgs = reactive(new Set())

const formDialog = ref(false)
const formMode = ref('add')
const deleteDialog = ref(false)
const selectedComponent = ref(null)
const showSnackbar = ref(false)
const snackbarText = ref('')

const stocks = computed(() => stockStore.stocks)
const stockGist = computed(() => stockStore.stockGist || { total_items: 0, in_stock: 0, low_stock: 0, no_stock: 0 })
const totalPages = computed(() => Math.max(1, Math.ceil((stockStore.totalItems || 0) / itemsPerPage)))

const formatCurrency = (val) =>
  `₹${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(Number(val || 0))}`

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
      itemsPerPage,
      search: searchQuery.value || '',
      extraParams: stockFilter.value ? { stock_status: stockFilter.value } : {},
    },
    force
  )

const setStockFilter = (status) => {
  stockFilter.value = status
  page.value = 1
  loadStocks(true)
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

const handleSaved = async () => {
  formDialog.value = false
  snackbarText.value = formMode.value === 'add' ? 'Component added' : 'Component updated'
  showSnackbar.value = true
  await Promise.all([loadStocks(true), stockStore.fetchStockGist()])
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
  width: 34px;
  height: 34px;
  border: 1px solid #e4e4e7;
  border-radius: 4px;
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
