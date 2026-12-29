<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Vendors"
      :subtitle="`Manage ${vendorStore.totalVendors} suppliers and spending`"
    >
      <template #actions>
        <v-btn color="primary" prepend-icon="mdi-plus" @click="openAddDialog">
          Add vendor
        </v-btn>
      </template>
    </PageHeader>

    <v-row dense class="mb-5">
      <v-col cols="6" md="3">
        <KpiCard
          label="Total vendors"
          :value="vendorStore.totalVendors"
          :meta="`${vendorStore.activeVendors} active`"
          icon="mdi-store-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Total orders"
          :value="vendorStore.totalOrders"
          meta="Across all vendors"
          icon="mdi-cart-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Total spend"
          :value="formatCurrency(vendorStore.totalSpent)"
          meta="Cumulative value"
          icon="mdi-currency-inr"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="With logos"
          :value="vendorStore.vendorsWithIcons"
          :meta="`${iconPct}% complete`"
          icon="mdi-image-outline"
        />
      </v-col>
    </v-row>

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
            <div class="vendor-card pa-4 h-100 d-flex flex-column">
              <div class="d-flex align-center ga-3 mb-3">
                <v-avatar size="40" class="vendor-avatar flex-shrink-0">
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
                  <div class="vendor-meta tabular-nums">
                    {{ vendor.order_count || 0 }} orders · {{ formatCurrency(vendor.total_spent) }}
                  </div>
                </div>
              </div>

              <div class="vendor-details flex-grow-1 mb-3">
                <div v-if="vendor.contact_email" class="detail-line text-truncate">
                  <v-icon size="13" color="#71717a">mdi-email-outline</v-icon>
                  <span>{{ vendor.contact_email }}</span>
                </div>
                <div v-if="vendor.website" class="detail-line text-truncate">
                  <v-icon size="13" color="#71717a">mdi-web</v-icon>
                  <span>{{ vendor.website }}</span>
                </div>
                <div v-if="vendor.phone_number" class="detail-line text-truncate">
                  <v-icon size="13" color="#71717a">mdi-phone-outline</v-icon>
                  <span>{{ vendor.phone_number }}</span>
                </div>
              </div>

              <div class="d-flex ga-2 pt-2 border-top-hairline">
                <v-btn size="x-small" variant="outlined" class="flex-grow-1" @click="openEditDialog(vendor)">
                  Edit
                </v-btn>
                <v-btn size="x-small" variant="text" color="secondary" icon="mdi-delete-outline" :aria-label="`Delete ${vendor.vendor_name}`" title="Delete" @click="openDeleteDialog(vendor)" />
              </div>
            </div>
          </v-col>
        </v-row>
      </div>

      <!-- List view -->
      <v-table v-else density="comfortable">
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

    <v-snackbar v-model="showSnackbar" color="primary" :timeout="3000" location="bottom right">
      {{ snackbarText }}
    </v-snackbar>
  </v-container>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useVendorStore } from '@/stores/vendorStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import KpiCard from '@/components/ui/KpiCard.vue'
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

const showSnackbar = ref(false)
const snackbarText = ref('')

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
  snackbarText.value = formMode.value === 'add' ? 'Vendor added' : 'Vendor updated'
  showSnackbar.value = true
  await loadVendors()
}

const confirmDelete = async () => {
  if (!selectedVendor.value) return
  try {
    await vendorStore.deleteVendor(selectedVendor.value.vendor_id)
    deleteDialog.value = false
    snackbarText.value = 'Vendor deleted'
    showSnackbar.value = true
    await loadVendors()
  } catch (err) {
    snackbarText.value = err.message || 'Failed to delete vendor'
    showSnackbar.value = true
  }
}

onMounted(loadVendors)
</script>

<style scoped>
.vendor-card {
  border: 1px solid #e4e4e7;
  border-radius: 6px;
  background: #ffffff;
  transition: border-color 0.15s ease;
}

.vendor-card:hover {
  border-color: #a1a1aa;
}

.vendor-avatar {
  background: #f4f4f5;
  border: 1px solid #e4e4e7;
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
  color: #18181b;
}

.vendor-name {
  font-size: 14px;
  font-weight: 600;
  color: #09090b;
}

.vendor-meta {
  font-size: 12px;
  color: #71717a;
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
  color: #52525b;
}

.border-top-hairline {
  border-top: 1px solid #f4f4f5;
}

.min-w-0 {
  min-width: 0;
}
</style>
