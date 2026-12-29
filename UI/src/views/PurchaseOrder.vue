<template>
  <v-container fluid class="create-order-page">
    <div class="d-flex align-end justify-space-between flex-wrap ga-2 mb-3">
      <div>
        <v-btn variant="text" size="small" density="compact" prepend-icon="mdi-arrow-left" class="px-0 mb-1 text-medium-emphasis" @click="goBack">
          Back to Orders
        </v-btn>
        <h1 class="page-title">Create Purchase Order</h1>
        <p class="page-subtitle">Record a component purchase and update inventory stock</p>
      </div>
    </div>

    <v-form ref="orderForm" v-model="valid" @submit.prevent="handleSubmit" lazy-validation>
      <div class="po-layout">
        <!-- Main Left Column: Items + Notes -->
        <div class="d-flex flex-column ga-3 min-w-0">
          <v-card elevation="0" class="content-card">
            <div class="d-flex align-center justify-space-between px-3 py-2 po-card-header border-bottom-hairline">
              <div class="d-flex align-center ga-2">
                <v-icon size="16" color="primary">mdi-cart-outline</v-icon>
                <span class="text-body-2 font-weight-semibold">Order Items</span>
                <span class="text-caption text-medium-emphasis font-mono">({{ form.items.length }})</span>
              </div>
              <v-btn color="primary" size="small" density="compact" prepend-icon="mdi-plus" @click="addOrderItem">
                Add item
              </v-btn>
            </div>

            <div class="pa-3">
              <div v-if="form.items.length === 0" class="empty-state">
                <v-icon size="32" class="text-medium-emphasis">mdi-cart-outline</v-icon>
                <p class="text-body-2 font-weight-medium mt-2 mb-1">No items added</p>
                <p class="text-caption text-medium-emphasis mb-3">Start adding components to your purchase order</p>
                <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="addOrderItem">
                  Add first item
                </v-btn>
              </div>

              <div v-else class="d-flex flex-column ga-2">
                <div class="po-item-head">
                  <span>Component</span>
                  <span>Qty</span>
                  <span>Unit Cost</span>
                  <span>Total</span>
                  <span />
                </div>

                <div v-for="(item, i) in form.items" :key="i" class="po-item-row">
                  <div class="d-flex ga-1 align-center min-w-0">
                    <v-autocomplete
                      v-model="item.id"
                      :items="components"
                      item-title="name"
                      item-value="id"
                      :loading="stockStore.loading"
                      :rules="[v => !!v || 'Required']"
                      variant="outlined"
                      density="compact"
                      clearable
                      placeholder="Select component..."
                      hide-details="auto"
                      class="flex-1-1 min-w-0"
                      @update:model-value="val => onComponentChange(val, i)"
                    >
                      <template #item="{ props, item }">
                        <v-list-item v-bind="props">
                          <template #prepend>
                            <v-avatar size="28" rounded="sm" class="comp-thumb">
                              <v-img v-if="item.raw.filename" :src="item.raw.filename" cover />
                              <v-icon v-else size="16">mdi-chip</v-icon>
                            </v-avatar>
                          </template>
                          <v-list-item-subtitle class="text-caption">
                            {{ item.raw.category_name }}
                          </v-list-item-subtitle>
                        </v-list-item>
                      </template>
                      <template #selection="{ item }">
                        <div class="d-flex align-center ga-2 min-w-0">
                          <v-avatar size="20" rounded="sm" class="comp-thumb flex-shrink-0">
                            <v-img v-if="item.raw.filename" :src="item.raw.filename" cover />
                            <v-icon v-else size="12">mdi-chip</v-icon>
                          </v-avatar>
                          <span class="text-truncate">{{ item.raw.name }}</span>
                        </div>
                      </template>
                    </v-autocomplete>
                    <v-btn
                      icon="mdi-plus"
                      variant="outlined"
                      size="x-small"
                      :aria-label="`Add component for item ${i + 1}`"
                      title="Create new component"
                      @click="openComponentDialog(i)"
                    />
                  </div>

                  <v-text-field
                    v-model.number="item.quantity"
                    type="number"
                    min="1"
                    :rules="[v => v > 0 || '> 0']"
                    variant="outlined"
                    density="compact"
                    hide-details="auto"
                    aria-label="Quantity"
                    @input="calculateFromQuantityOrUnitCost(i)"
                  />

                  <v-text-field
                    v-model.number="item.unit_cost"
                    type="number"
                    min="0"
                    step="0.01"
                    :rules="[v => v >= 0 || '>= 0']"
                    variant="outlined"
                    density="compact"
                    prefix="₹"
                    hide-details="auto"
                    aria-label="Unit cost"
                    @input="calculateFromQuantityOrUnitCost(i)"
                  />

                  <v-text-field
                    v-model.number="item.total"
                    type="number"
                    min="0"
                    step="0.01"
                    variant="outlined"
                    density="compact"
                    prefix="₹"
                    hide-details="auto"
                    aria-label="Line total"
                    @input="calculateFromTotal(i)"
                  />

                  <v-btn
                    icon="mdi-delete-outline"
                    color="error"
                    size="x-small"
                    variant="text"
                    :aria-label="`Remove item ${i + 1}`"
                    title="Remove item"
                    :disabled="form.items.length === 1"
                    @click="removeOrderItem(i)"
                  />
                </div>
              </div>
            </div>
          </v-card>

          <v-card elevation="0" class="content-card">
            <div class="px-3 py-2 po-card-header border-bottom-hairline text-body-2 font-weight-semibold">
              Notes
            </div>
            <div class="pa-3">
              <v-textarea
                v-model="form.notes"
                rows="2"
                variant="outlined"
                density="compact"
                placeholder="Optional invoice number, shipping info, or order notes..."
                counter
                maxlength="500"
                hide-details="auto"
              />
            </div>
          </v-card>
        </div>

        <!-- Sticky Right Sidebar: Vendor, Date, Summary & Save -->
        <v-card elevation="0" class="content-card po-sidebar">
          <div class="px-3 py-2 po-card-header border-bottom-hairline text-body-2 font-weight-semibold">
            Order Details
          </div>
          <div class="pa-3 d-flex flex-column ga-3">
            <div>
              <label class="po-field-label">Vendor *</label>
              <div class="d-flex ga-1 align-center">
                <v-autocomplete
                  v-model="form.vendor_id"
                  :items="vendors"
                  item-title="vendor_name"
                  item-value="vendor_id"
                  :loading="vendorStore.loading"
                  :rules="[v => !!v || 'Vendor is required']"
                  variant="outlined"
                  density="compact"
                  clearable
                  placeholder="Choose vendor..."
                  hide-details="auto"
                  class="flex-1-1 min-w-0"
                >
                  <template #item="{ props, item }">
                    <v-list-item v-bind="props">
                      <template #prepend>
                        <v-avatar size="26" class="comp-thumb">
                          <v-img v-if="item.raw.filename" :src="item.raw.filename" cover />
                          <v-icon v-else size="14">mdi-store-outline</v-icon>
                        </v-avatar>
                      </template>
                    </v-list-item>
                  </template>
                </v-autocomplete>
                <v-btn
                  icon="mdi-plus"
                  variant="outlined"
                  size="x-small"
                  aria-label="Add vendor"
                  title="Add vendor"
                  @click="openVendorDialog"
                />
              </div>
            </div>

            <div>
              <label class="po-field-label">Purchase Date *</label>
              <v-text-field
                v-model="form.order_date"
                type="date"
                :rules="[v => !!v || 'Date is required']"
                variant="outlined"
                density="compact"
                :max="new Date().toISOString().split('T')[0]"
                hide-details="auto"
              />
            </div>

            <v-divider />

            <div class="d-flex flex-column ga-2">
              <div class="summary-row">
                <span class="text-caption text-medium-emphasis">Line items</span>
                <span class="text-body-2 font-mono font-weight-medium">{{ form.items.length }}</span>
              </div>
              <div class="summary-row">
                <span class="text-caption text-medium-emphasis">Total quantity</span>
                <span class="text-body-2 font-mono font-weight-medium">{{ totalQuantity }}</span>
              </div>
              <v-divider class="my-1" />
              <div class="summary-row">
                <span class="text-body-2 font-weight-semibold">Grand total</span>
                <span class="text-h6 font-mono font-weight-bold text-primary">
                  {{ formatCurrency(grandTotal) }}
                </span>
              </div>
            </div>

            <v-btn
              block
              color="primary"
              type="submit"
              :loading="saving"
              :disabled="!valid || form.items.length === 0"
              prepend-icon="mdi-check"
            >
              Save Purchase Order
            </v-btn>
            <v-btn block variant="outlined" size="small" @click="goBack">Cancel</v-btn>
          </div>
        </v-card>
      </div>
    </v-form>

    <!-- Dialogs -->
    <vendor-form-dialog v-model="vendorDialog" :vendor-item="selectedVendor" @success="handleVendorSuccess" />

    <component-form-dialog v-model="componentDialog" :component-item="selectedComponent" :categories="categories"
      :boxes="boxes" @success="handleComponentSuccess" @add-category="categoryDialog = true"
      @add-box="boxDialog = true" />

    <category-form-dialog v-model="categoryDialog" @success="handleCategorySuccess" />

    <box-form-dialog v-model="boxDialog" @success="handleBoxSuccess" />
    <!-- Confirmation Dialog -->
    <confirm-dialog v-model="confirmDialog" title="Confirm Purchase Order" subtitle="Please review your order details"
      :message="`You are about to create a purchase order for ${selectedVendorName} with ${form.items.length} item(s) totaling ${formatCurrency(grandTotal)}.`"
      icon="mdi-cart-check" color="primary" confirm-text="Create Order" cancel-text="Review Order"
      @confirm="handleConfirmSave">
      <template #details>
        <v-card variant="tonal" color="primary" class="mt-4">
          <v-card-text class="pa-4">
            <div class="d-flex justify-space-between mb-2">
              <span class="text-body-2">Vendor:</span>
              <span class="text-body-2 font-weight-bold">{{ selectedVendorName }}</span>
            </div>
            <div class="d-flex justify-space-between mb-2">
              <span class="text-body-2">Order Date:</span>
              <span class="text-body-2 font-weight-bold">
                {{ new Date(form.order_date).toLocaleDateString('en-IN', {
                  year: 'numeric',
                  month: 'short',
                  day: 'numeric'
                }) }}
              </span>
            </div>
            <div class="d-flex justify-space-between mb-2">
              <span class="text-body-2">Total Items:</span>
              <span class="text-body-2 font-weight-bold">{{ form.items.length }}</span>
            </div>
            <div class="d-flex justify-space-between mb-2">
              <span class="text-body-2">Total Quantity:</span>
              <span class="text-body-2 font-weight-bold">{{ totalQuantity }}</span>
            </div>
            <v-divider class="my-3" />
            <div class="d-flex justify-space-between">
              <span class="text-subtitle-1 font-weight-bold">Grand Total:</span>
              <span class="text-h6 font-weight-bold text-primary">
                {{ formatCurrency(grandTotal) }}
              </span>
            </div>
          </v-card-text>
        </v-card>
      </template>
    </confirm-dialog>
  </v-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useVendorStore } from '@/stores/vendorStore'
import { useStockStore } from '@/stores/stockStore'
import { useCategoryStore } from '@/stores/categoryStore'
import { useBoxStore } from '@/stores/boxStore'
import { useOrderStore } from '@/stores/orderStore'
import { useNotification } from '@/composables/useNotification'
import VendorFormDialog from '@/components/dialogs/VendorFormDialog.vue'
import ComponentFormDialog from '@/components/dialogs/ComponentFormDialog.vue'
import CategoryFormDialog from '@/components/dialogs/CategoryFormDialog.vue'
import BoxFormDialog from '@/components/dialogs/BoxFormDialog.vue'
import ConfirmDialog from '@/components/dialogs/ConfirmDialog.vue'

const router = useRouter()
const vendorStore = useVendorStore()
const stockStore = useStockStore()
const categoryStore = useCategoryStore()
const boxStore = useBoxStore()
const orderStore = useOrderStore()
const { success, error, info } = useNotification()

const orderForm = ref(null)
const valid = ref(false)
const saving = ref(false)
const components = ref([])
const vendors = ref([])

// Reactive lists from stores
const categories = computed(() => categoryStore.categories)
const boxes = computed(() => boxStore.boxes)

// Form data
const form = ref({
  vendor_id: null,
  order_date: new Date().toISOString().slice(0, 10),
  order_url: '',
  notes: '',
  items: [{ id: null, category_name: '', quantity: 1, unit_cost: 0, total: 0 }]
})

// Dialogs
const vendorDialog = ref(false)
const componentDialog = ref(false)
const categoryDialog = ref(false)
const boxDialog = ref(false)
const confirmDialog = ref(false)
const currentItemIndex = ref(null)

// Selected items for editing
const selectedVendor = ref(null)
const selectedComponent = ref(null)

// Computed totals
const totalQuantity = computed(() => form.value.items.reduce((s, i) => s + (i.quantity || 0), 0))
const grandTotal = computed(() => form.value.items.reduce((s, i) => s + (i.total || 0), 0))
const formatCurrency = v => `₹${(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`

// Get selected vendor name for confirmation
const selectedVendorName = computed(() => {
  const vendor = vendors.value.find(v => v.vendor_id === form.value.vendor_id)
  return vendor?.vendor_name || 'Unknown Vendor'
})

const fetchData = async () => {
  try {
    const [componentsData, vendorsData] = await Promise.all([
      stockStore.allComponents(),
      vendorStore.allVendors()
    ])
    components.value = componentsData
    vendors.value = vendorsData
  } catch (err) {
    console.error('Error fetching data:', err)
    error('Failed to load data. Please refresh the page.')
  }
}

// Bidirectional calculation methods
const calculateFromQuantityOrUnitCost = i => {
  const item = form.value.items[i]
  item.total = (item.quantity || 0) * (item.unit_cost || 0)
}

const calculateFromTotal = i => {
  const item = form.value.items[i]
  if (item.quantity > 0) {
    item.unit_cost = (item.total || 0) / item.quantity
  }
}

// Methods
const addOrderItem = () => {
  form.value.items.push({ id: null, category_name: '', quantity: 1, unit_cost: 0, total: 0 })
}

const removeOrderItem = i => {
  form.value.items.splice(i, 1)
  info('Item removed from order')
}

const onComponentChange = (cid, i) => {
  const c = components.value.find(x => x.id === cid)
  if (c) {
    form.value.items[i].category_name = c.category_name
    form.value.items[i].component_id = c.id
  } else {
    form.value.items[i].category_name = ''
  }
}

const goBack = () => router.push({ name: 'Orders' })

// Dialog handlers
const openVendorDialog = () => {
  selectedVendor.value = null
  vendorDialog.value = true
}

const openComponentDialog = (index) => {
  currentItemIndex.value = index
  selectedComponent.value = null
  componentDialog.value = true
}

// Success handlers for dialogs
const handleVendorSuccess = async ({ data }) => {
  try {
    await vendorStore.createVendor({
      vendor_name: data.vendor_name,
      contact_email: data.contact_email,
      phone_number: data.phone_number ?? data.contact_phone,
      vendor_icon_name: data.vendor_icon_name,
      vendor_icon_type: data.vendor_icon_type,
      vendor_icon_content_base64: data.vendor_icon_content,
      website: data.website
    })
    await fetchData()
    success('Vendor created successfully!')
  } catch (err) {
    console.error('Error creating vendor:', err)
    error(
      err?.response?.data?.message ||
      err?.message ||
      'Failed to create vendor. Please try again.'
    )
  }
}

const handleComponentSuccess = async ({ data }) => {
  try {
    await stockStore.createComponent(data)
    await fetchData()

    // Auto-select the new component in the current item
    if (currentItemIndex.value !== null) {
      const latestComponent = components.value[components.value.length - 1]
      if (latestComponent) {
        form.value.items[currentItemIndex.value].id = latestComponent.id
        form.value.items[currentItemIndex.value].component_id = latestComponent.id
        form.value.items[currentItemIndex.value].category_name = latestComponent.category_name
      }
    }

    success('Component created and added to order!')
  } catch (err) {
    console.error('Error creating component:', err)
    error(
      err?.response?.data?.message ||
      err?.message ||
      'Failed to create component. Please try again.'
    )
  }
}

const handleCategorySuccess = async ({ data }) => {
  try {
    await categoryStore.createCategory(data)
    await categoryStore.fetchCategories()
    success('Category created successfully!')
  } catch (err) {
    console.error('Error creating category:', err)
    error(
      err?.response?.data?.message ||
      err?.message ||
      'Failed to create category. Please try again.'
    )
  }
}

const handleBoxSuccess = async ({ data }) => {
  try {
    await boxStore.createBox(data)
    await boxStore.fetchBoxes({
      pageSize: 1000000,
      page: 1
    })
    success('Storage box created successfully!')
  } catch (err) {
    console.error('Error creating box:', err)
    error(
      err?.response?.data?.message ||
      err?.message ||
      'Failed to create box. Please try again.'
    )
  }
}

const handleSubmit = async () => {
  const ok = await orderForm.value.validate()
  if (!ok || !form.value.items.length) {
    error('Please fill in all required fields correctly')
    return
  }

  // Show confirmation dialog instead of submitting directly
  confirmDialog.value = true
}

const handleConfirmSave = async () => {
  confirmDialog.value = false
  saving.value = true

  try {
    await orderStore.createOrder({
      vendor_id: form.value.vendor_id,
      order_date: form.value.order_date,
      order_url: form.value.order_url,
      notes: form.value.notes,
      items: form.value.items.map(item => ({
        component_id: item.id || item.component_id,
        quantity: item.quantity,
        unit_cost: item.unit_cost
      }))
    })

    // Clear the form
    form.value = {
      vendor_id: null,
      order_date: new Date().toISOString().slice(0, 10),
      order_url: '',
      notes: '',
      items: [{ id: null, category_name: '', quantity: 1, unit_cost: 0, total: 0 }]
    }

    // Reset form validation
    orderForm.value?.resetValidation()

    // Show success message
    success('Purchase order created successfully!')

    // Redirect after a delay
    setTimeout(() => {
      router.push({ name: 'Orders' })
    }, 1500)

  } catch (err) {
    console.error('Error creating order:', err)
    error(
      err?.response?.data?.message ||
      err?.message ||
      'Failed to create purchase order. Please try again.'
    )
  } finally {
    saving.value = false
  }
}

// Load initial data
onMounted(async () => {
  try {
    await Promise.all([
      categoryStore.fetchCategories(),
      boxStore.fetchBoxes({
        pageSize: 1000000,
        page: 1
      })
    ])
    await fetchData()
  } catch (err) {
    console.error('Error loading initial data:', err)
    error('Failed to load initial data. Please refresh the page.')
  }
})
</script>

<style scoped>
.create-order-page {
  background: var(--bg-canvas);
}

.po-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 316px;
  gap: 12px;
  align-items: start;
}

@media (max-width: 1024px) {
  .po-layout {
    grid-template-columns: minmax(0, 1fr);
  }
}

.po-sidebar {
  position: sticky;
  top: 56px;
}

.po-card-header {
  background: var(--bg-canvas);
}

.border-bottom-hairline {
  border-bottom: 1px solid var(--border-hairline);
}

.content-card {
  border: 1px solid var(--border-hairline);
  background: var(--bg-surface);
}

.po-field-label {
  display: block;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
  margin-bottom: 5px;
}

.po-item-head,
.po-item-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 82px 108px 108px 32px;
  gap: 8px;
  align-items: center;
}

.po-item-head {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
  padding: 0 2px;
}

@media (max-width: 960px) {
  .po-item-head {
    display: none;
  }

  .po-item-row {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-hairline);
  }
}

.empty-state {
  text-align: center;
  padding: 28px 16px;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.min-w-0 {
  min-width: 0;
}

:deep(.v-icon) {
  opacity: 1;
}
</style>
