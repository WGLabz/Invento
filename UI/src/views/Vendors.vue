<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Vendors"
      subtitle="Suppliers and order spend"
    >
      <template #actions>
        <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openAddDialog">
          Add vendor
        </v-btn>
      </template>
    </PageHeader>

    <div class="inline-stats mb-3">
      <span class="inline-stat"><strong class="font-mono">{{ vendorStore.totalVendors }}</strong> vendors ({{ vendorStore.activeVendors }} active)</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ vendorStore.totalOrders }}</strong> orders</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ formatCurrency(vendorStore.totalSpent) }}</strong> total spend</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ vendorStore.vendorsWithIcons }}</strong> with logos</span>
    </div>

    <DataToolbar
      v-model="searchQuery"
      placeholder="Search vendors by name or email..."
      @search="onSearch"
    >
      <template #actions>
        <v-btn-toggle v-model="viewMode" mandatory density="compact" variant="outlined" divided>
          <v-btn value="grid" size="small" aria-label="Grid view">
            <v-icon size="16">mdi-view-grid-outline</v-icon>
          </v-btn>
          <v-btn value="list" size="small" aria-label="List view">
            <v-icon size="16">mdi-view-list-outline</v-icon>
          </v-btn>
        </v-btn-toggle>
      </template>
    </DataToolbar>

    <v-card elevation="0">
      <SkeletonRows v-if="vendorStore.loading && vendors.length === 0" :rows="6" />

      <EmptyState
        v-else-if="vendors.length === 0"
        icon="mdi-store-outline"
        title="No vendors found"
        :description="searchQuery ? `No vendors match '${searchQuery}'.` : 'Add your first supplier to track orders.'"
      >
        <template #actions>
          <v-btn v-if="!searchQuery" color="primary" size="small" @click="openAddDialog">
            Add vendor
          </v-btn>
        </template>
      </EmptyState>

      <!-- Grid view -->
      <div v-else-if="viewMode === 'grid'" class="pa-4">
        <v-row dense>
          <v-col v-for="vendor in vendors" :key="vendor.vendor_id" cols="12" sm="6" md="4" lg="3">
            <div class="vendor-card pa-3 h-100 d-flex flex-column">
              <div class="d-flex align-center ga-2 mb-2">
                <v-avatar size="36" class="vendor-avatar comp-thumb flex-shrink-0">
                  <img
                    v-if="vendor.icon_url && !failedIcons.has(vendor.vendor_id)"
                    :src="vendor.icon_url"
                    :alt="vendor.vendor_name"
                    class="vendor-img"
                    @error="failedIcons.add(vendor.vendor_id)"
                  />
                  <span v-else class="vendor-initials">{{ getInitials(vendor.vendor_name) }}</span>
                </v-avatar>
                <div class="min-w-0 flex-grow-1">
                  <div class="vendor-name text-truncate" :title="vendor.vendor_name">
                    {{ vendor.vendor_name }}
                  </div>
                  <div class="vendor-meta font-mono">
                    {{ formatCurrency(vendor.total_spent) }}
                  </div>
                </div>
              </div>

              <div class="vendor-details flex-grow-1 mb-2">
                <div v-if="vendor.contact_email" class="detail-line text-truncate">
                  <v-icon size="13" class="detail-icon">mdi-email-outline</v-icon>
                  <span>{{ vendor.contact_email }}</span>
                </div>
                <div v-if="vendor.website" class="detail-line text-truncate">
                  <v-icon size="13" class="detail-icon">mdi-web</v-icon>
                  <span>{{ vendor.website }}</span>
                </div>
                <div v-if="vendor.phone_number" class="detail-line text-truncate">
                  <v-icon size="13" class="detail-icon">mdi-phone-outline</v-icon>
                  <span>{{ vendor.phone_number }}</span>
                </div>
              </div>

              <div class="d-flex align-center justify-space-between pt-2 mt-auto border-top-hairline">
                <span class="text-caption text-medium-emphasis font-mono">
                  {{ vendor.order_count || 0 }} {{ (vendor.order_count || 0) === 1 ? 'order' : 'orders' }}
                </span>
                <div class="d-flex ga-1">
                  <v-btn size="x-small" variant="text" color="primary" icon="mdi-pencil-outline" :aria-label="`Edit ${vendor.vendor_name}`" title="Edit" @click="openEditDialog(vendor)" />
                  <v-btn size="x-small" variant="text" color="error" icon="mdi-delete-outline" :aria-label="`Delete ${vendor.vendor_name}`" title="Delete" @click="openDeleteDialog(vendor)" />
                </div>
              </div>
            </div>
          </v-col>
        </v-row>
      </div>

      <!-- List view -->
      <v-table v-else density="compact">
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Contact</th>
            <th class="text-right">Orders</th>
            <th class="text-right">Spent</th>
            <th class="text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="vendor in vendors" :key="vendor.vendor_id">
            <td>
              <div class="d-flex align-center ga-3">
                <v-avatar size="32" class="vendor-avatar">
                  <img
                    v-if="vendor.icon_url && !failedIcons.has(vendor.vendor_id)"
                    :src="vendor.icon_url"
                    :alt="vendor.vendor_name"
                    class="vendor-img"
                    @error="failedIcons.add(vendor.vendor_id)"
                  />
                  <span v-else class="vendor-initials text-caption">{{ getInitials(vendor.vendor_name) }}</span>
                </v-avatar>
                <div>
                  <div class="font-weight-medium">{{ vendor.vendor_name }}</div>
                  <div v-if="vendor.website" class="text-caption text-medium-emphasis">{{ vendor.website }}</div>
                </div>
              </div>
            </td>
            <td class="text-medium-emphasis">{{ vendor.contact_email || vendor.phone_number || '—' }}</td>
            <td class="text-right tabular-nums">{{ vendor.order_count || 0 }}</td>
            <td class="text-right tabular-nums font-weight-medium">{{ formatCurrency(vendor.total_spent) }}</td>
            <td class="text-right">
              <v-btn size="x-small" variant="text" icon="mdi-pencil-outline" :aria-label="`Edit ${vendor.vendor_name}`" title="Edit" @click="openEditDialog(vendor)" />
              <v-btn size="x-small" variant="text" icon="mdi-delete-outline" :aria-label="`Delete ${vendor.vendor_name}`" title="Delete" @click="openDeleteDialog(vendor)" />
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <VendorFormDialog
      v-model="formDialog"
      :vendor="selectedVendor"
      :mode="formMode"
      @saved="handleSaved"
    />
    <DeleteConfirmDialog
      v-model="deleteDialog"
      :item-name="selectedVendor?.vendor_name"
      item-type="vendor"
      @confirm="confirmDelete"
    />

  </v-container>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useVendorStore } from '@/stores/vendorStore'
import { useNotification } from '@/composables/useNotification'
import PageHeader from '@/components/ui/PageHeader.vue'
import DataToolbar from '@/components/ui/DataToolbar.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonRows from '@/components/ui/SkeletonRows.vue'
import VendorFormDialog from '@/components/dialogs/VendorFormDialog.vue'
import DeleteConfirmDialog from '@/components/dialogs/DeleteConfirmDialog.vue'

const vendorStore = useVendorStore()

const searchQuery = ref('')
const viewMode = ref('grid')
const failedIcons = reactive(new Set())

const formDialog = ref(false)
const formMode = ref('add')
const deleteDialog = ref(false)
const selectedVendor = ref(null)

const { success, error } = useNotification()

const vendors = computed(() => vendorStore.vendors)
const iconPct = computed(() => {
  if (!vendorStore.totalVendors) return 0
  return Math.round((vendorStore.vendorsWithIcons / vendorStore.totalVendors) * 100)
})

const formatCurrency = (val) =>
  `₹${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(Number(val || 0))}`

const getInitials = (name = '') =>
  name
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0] || '')
    .join('')
    .toUpperCase() || 'V'

const loadVendors = () =>
  vendorStore.fetchVendors({
    page: 1,
    page_size: 100,
    search: searchQuery.value || undefined,
  })

const onSearch = () => loadVendors()

const openAddDialog = () => {
  selectedVendor.value = null
  formMode.value = 'add'
  formDialog.value = true
}

const openEditDialog = (vendor) => {
  selectedVendor.value = vendor
  formMode.value = 'edit'
  formDialog.value = true
}

const openDeleteDialog = (vendor) => {
  selectedVendor.value = vendor
  deleteDialog.value = true
}

const handleSaved = async () => {
  formDialog.value = false
  success(formMode.value === 'add' ? 'Vendor added' : 'Vendor updated')
  await loadVendors()
}

const confirmDelete = async () => {
  if (!selectedVendor.value) return
  try {
    await vendorStore.deleteVendor(selectedVendor.value.vendor_id)
    deleteDialog.value = false
    success('Vendor deleted')
    await loadVendors()
  } catch (err) {
    error(err.message || 'Failed to delete vendor')
  }
}

onMounted(loadVendors)
</script>

<style scoped>
.vendor-card {
  border: 1px solid var(--border-hairline);
  border-radius: 6px;
  background: var(--bg-surface);
  transition: border-color 0.15s ease;
}

.vendor-card:hover {
  border-color: var(--border-strong);
}

.vendor-avatar {
  background: var(--bg-subtle);
  border: 1px solid var(--border-hairline);
}

.vendor-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  padding: 4px;
}

.vendor-initials {
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-primary);
}

.vendor-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--ink-primary);
}

.vendor-meta {
  font-size: 12px;
  color: var(--ink-muted);
}

.vendor-details {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.detail-line {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--ink-secondary);
}

.detail-icon {
  color: var(--ink-muted);
}

.border-top-hairline {
  border-top: 1px solid var(--border-hairline);
}

.min-w-0 {
  min-width: 0;
}
</style>
