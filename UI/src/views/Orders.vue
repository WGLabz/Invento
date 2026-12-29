<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Purchase Orders"
      subtitle="Track orders and cumulative spend"
    >
      <template #actions>
        <v-btn variant="outlined" size="small" prepend-icon="mdi-download-outline" :disabled="!orders.length" @click="exportCsv">
          Export CSV
        </v-btn>
        <v-btn color="primary" size="small" prepend-icon="mdi-plus" to="/purchaseorder">
          Create purchase
        </v-btn>
      </template>
    </PageHeader>

    <div class="inline-stats mb-3">
      <span class="inline-stat"><strong class="font-mono">{{ orderStore.meta.total_orders }}</strong> orders</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono text-warning">{{ orderStore.meta.pending_orders }}</strong> pending</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono text-success">{{ orderStore.meta.delivered_orders }}</strong> delivered</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ formatCurrency(orderStore.meta.total_spent) }}</strong> total spend</span>
    </div>

    <DataToolbar
      v-model="searchQuery"
      placeholder="Search by vendor or order #..."
      @search="onSearch"
    >
      <template #filters>
        <v-autocomplete
          v-model="statusFilter"
          :items="['Pending', 'Delivered', 'Cancelled']"
          placeholder="All statuses"
          clearable
          variant="outlined"
          density="compact"
          hide-details
          style="min-width: 160px; background: var(--bg-surface)"
          @update:model-value="onSearch"
        />
      </template>
    </DataToolbar>

    <v-card elevation="0">
      <SkeletonRows v-if="orderStore.loading && orders.length === 0" :rows="8" />

      <EmptyState
        v-else-if="orders.length === 0"
        icon="mdi-cart-outline"
        title="No orders found"
        description="Create a purchase order to start tracking stock arrivals."
      >
        <template #actions>
          <v-btn color="primary" size="small" to="/purchaseorder">Create purchase</v-btn>
        </template>
      </EmptyState>

      <v-table v-else density="compact">
        <thead>
          <tr>
            <th>Order</th>
            <th>Vendor</th>
            <th>Date</th>
            <th class="text-right">Items</th>
            <th>Status</th>
            <th class="text-right">Total</th>
            <th class="text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="order in orders"
            :key="order.order_id"
            class="clickable-row"
            @click="viewOrder(order)"
          >
            <td class="font-mono font-weight-medium">#{{ order.order_id }}</td>
            <td>{{ order.vendor_name || '—' }}</td>
            <td class="text-medium-emphasis font-mono">{{ formatDate(order.order_date) }}</td>
            <td class="text-right font-mono">{{ order.item_count }}</td>
            <td @click.stop>
              <v-menu location="bottom start">
                <template #activator="{ props: menuProps }">
                  <button v-bind="menuProps" class="status-menu-trigger" :title="`Change status for order #${order.order_id}`">
                    <StatusBadge :label="order.status || 'Pending'" :variant="orderStatusVariant(order.status)" dot />
                  </button>
                </template>
                <v-list density="compact" min-width="140">
                  <v-list-item
                    v-for="s in orderStatusOptions"
                    :key="s"
                    :title="s"
                    :active="(order.status || 'Pending') === s"
                    @click="changeOrderStatus(order, s)"
                  />
                </v-list>
              </v-menu>
            </td>
            <td class="text-right font-mono font-weight-medium">
              {{ formatCurrency(order.total_cost || order.total_value) }}
            </td>
            <td class="text-right text-no-wrap" @click.stop>
              <v-btn size="x-small" variant="text" color="primary" icon="mdi-eye-outline" :aria-label="`View order #${order.order_id}`" title="View" @click="viewOrder(order)" />
              <v-btn size="x-small" variant="text" color="error" icon="mdi-delete-outline" :aria-label="`Delete order #${order.order_id}`" title="Delete" @click="deleteOrder(order)" />
            </td>
          </tr>
        </tbody>
      </v-table>

      <div class="d-flex align-center justify-space-between flex-wrap ga-2 px-3 py-2 border-top-hairline">
        <div class="d-flex align-center ga-2">
          <span class="text-caption text-medium-emphasis tabular-nums">
            {{ orderStore.totalItems }} total · Page {{ page }} of {{ totalPages }}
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
          @update:model-value="loadOrders"
        />
      </div>
    </v-card>

    <!-- Order Detail Dialog -->
    <v-dialog v-model="detailDialog" max-width="720">
      <v-card v-if="selectedOrderDetail" elevation="0">
        <div class="d-flex align-center justify-space-between pa-4 border-bottom-hairline">
          <div>
            <div class="text-subtitle-1 font-weight-bold">Order #{{ selectedOrderDetail.order_id }}</div>
            <div class="text-caption text-medium-emphasis">
              {{ selectedOrderDetail.vendor_name || 'Unknown vendor' }} · {{ formatDate(selectedOrderDetail.order_date) }}
            </div>
          </div>
          <div class="d-flex align-center ga-2">
            <v-autocomplete
              :model-value="selectedOrderDetail.status || 'Pending'"
              :items="orderStatusOptions"
              density="compact"
              variant="outlined"
              hide-details
              style="width: 140px"
              aria-label="Order status"
              @update:model-value="(val) => val && changeOrderStatus(selectedOrderDetail, val)"
            />
            <v-btn icon="mdi-close" size="small" variant="text" aria-label="Close order details" @click="detailDialog = false" />
          </div>
        </div>
        <v-table density="compact">
          <thead>
            <tr>
              <th>Component</th>
              <th class="text-right">Qty</th>
              <th class="text-right">Unit Cost</th>
              <th class="text-right">Line Total</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="part in selectedOrderDetail.parts || []" :key="part.order_part_id">
              <td>
                <div class="font-weight-medium">{{ part.component_name || `Component #${part.component_id}` }}</div>
                <div v-if="part.category_name" class="text-caption text-medium-emphasis">{{ part.category_name }}</div>
              </td>
              <td class="text-right tabular-nums">{{ part.quantity_ordered }}</td>
              <td class="text-right tabular-nums">{{ formatCurrency(part.unit_cost) }}</td>
              <td class="text-right tabular-nums font-weight-medium">{{ formatCurrency(part.line_total) }}</td>
            </tr>
          </tbody>
        </v-table>
        <div class="d-flex justify-end pa-4 border-top-hairline">
          <div class="text-right">
            <div class="text-caption text-medium-emphasis">Order Total</div>
            <div class="text-h6 font-weight-bold tabular-nums">
              {{ formatCurrency(selectedOrderDetail.total_cost || selectedOrderDetail.total_value) }}
            </div>
          </div>
        </div>
      </v-card>
    </v-dialog>

    <DeleteConfirmDialog
      v-model="confirmDeleteDialog"
      :item-name="orderToDelete ? `Order #${orderToDelete.order_id}` : ''"
      item-type="order"
      @confirm="confirmDelete"
    />

  </v-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useOrderStore } from '@/stores/orderStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import DataToolbar from '@/components/ui/DataToolbar.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonRows from '@/components/ui/SkeletonRows.vue'
import { exportToCsv } from '@/utils/exportCsv'
import DeleteConfirmDialog from '@/components/dialogs/DeleteConfirmDialog.vue'
import { useSettingsStore } from '@/stores/settingsStore'
import { useNotification } from '@/composables/useNotification'

const orderStore = useOrderStore()
const settingsStore = useSettingsStore()

const page = ref(1)
const itemsPerPage = computed(() => settingsStore.itemsPerPage || 15)
const searchQuery = ref('')
const statusFilter = ref(null)

const detailDialog = ref(false)
const selectedOrderDetail = ref(null)
const confirmDeleteDialog = ref(false)
const orderToDelete = ref(null)
const { success, error } = useNotification()

const orders = computed(() => orderStore.orders)
const totalPages = computed(() => Math.max(1, Math.ceil((orderStore.totalItems || 0) / itemsPerPage.value)))

const orderStatusOptions = ['Pending', 'Delivered', 'Cancelled']

const orderStatusVariant = (status) => {
  const s = (status || '').toLowerCase()
  if (s === 'delivered') return 'success'
  if (s === 'cancelled') return 'error'
  return 'warning'
}

const formatDate = (d) =>
  d ? new Date(d).toLocaleDateString('en-IN', { year: 'numeric', month: 'short', day: 'numeric' }) : '—'

const formatCurrency = (val) =>
  `₹${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(Number(val || 0))}`

const exportCsv = () =>
  exportToCsv('invento-orders.csv', orders.value, [
    { key: 'order_id', label: 'Order ID' },
    { key: 'vendor_name', label: 'Vendor' },
    { key: 'order_date', label: 'Date' },
    { key: 'item_count', label: 'Items' },
    { key: 'status', label: 'Status' },
    { key: 'total_cost', label: 'Total Cost' },
  ])

const onPageSizeChange = (val) => {
  if (!val) return
  settingsStore.setItemsPerPage(Number(val))
  page.value = 1
  loadOrders()
}

const loadOrders = async () => {
  await Promise.all([
    orderStore.fetchOrders({
      page: page.value,
      page_size: itemsPerPage.value,
      search: searchQuery.value || undefined,
      status: statusFilter.value || undefined,
    }),
    orderStore.fetchOrdersMeta(),
  ])
}

const onSearch = () => {
  page.value = 1
  loadOrders()
}

const changeOrderStatus = async (order, newStatus) => {
  if (!order?.order_id || !newStatus || order.status === newStatus) return
  try {
    const updated = await orderStore.updateOrder(order.order_id, { status: newStatus })
    if (selectedOrderDetail.value?.order_id === order.order_id) {
      selectedOrderDetail.value = updated
    }
    success(`Order #${order.order_id} marked ${newStatus}`)
    await loadOrders()
  } catch (err) {
    error(err?.response?.data?.detail || err?.message || 'Failed to update order status')
  }
}

const applyStatusFilter = (status) => {
  statusFilter.value = status
  onSearch()
}

const viewOrder = async (order) => {
  selectedOrderDetail.value = await orderStore.fetchOrder(order.order_id)
  detailDialog.value = true
}

const deleteOrder = (order) => {
  orderToDelete.value = order
  confirmDeleteDialog.value = true
}

const confirmDelete = async () => {
  if (!orderToDelete.value) return
  try {
    await orderStore.deleteOrder(orderToDelete.value.order_id)
    confirmDeleteDialog.value = false
    success('Order deleted')
    await loadOrders()
  } catch (err) {
    error(err.message || 'Failed to delete order')
  }
}

onMounted(loadOrders)
</script>

<style scoped>
.clickable-row {
  cursor: pointer;
}

.status-menu-trigger {
  background: transparent;
  border: none;
  padding: 0;
  cursor: pointer;
}

.border-top-hairline {
  border-top: 1px solid var(--border-hairline);
}

.border-bottom-hairline {
  border-bottom: 1px solid var(--border-hairline);
}
</style>
