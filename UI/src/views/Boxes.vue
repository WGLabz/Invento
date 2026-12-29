<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Storage Boxes"
      :subtitle="`Manage ${boxStore.totalBoxes} physical containers and labels`"
    >
      <template #actions>
        <v-btn variant="outlined" prepend-icon="mdi-printer-outline" :to="{ name: 'BoxLabelsPrint' }">
          Print labels
        </v-btn>
        <v-btn color="primary" prepend-icon="mdi-plus" @click="openAddDialog">
          Add box
        </v-btn>
      </template>
    </PageHeader>

    <v-row dense class="mb-5">
      <v-col cols="6" md="3">
        <KpiCard
          label="Total boxes"
          :value="boxStore.totalBoxes"
          meta="Storage containers"
          icon="mdi-package-variant-closed"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="In use"
          :value="boxStore.activeBoxes"
          meta="Holding items"
          icon="mdi-check-circle-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Empty"
          :value="boxStore.emptyBoxes"
          meta="Available space"
          icon="mdi-package-variant"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Components"
          :value="boxStore.totalComponents"
          meta="Stored in boxes"
          icon="mdi-cube-outline"
        />
      </v-col>
    </v-row>

    <DataToolbar
      v-model="searchQuery"
      placeholder="Search boxes by label or code..."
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
      <SkeletonRows v-if="boxStore.loading && boxes.length === 0" :rows="6" />

      <EmptyState
        v-else-if="boxes.length === 0"
        icon="mdi-package-variant"
        title="No boxes found"
        :description="searchQuery ? `No boxes match '${searchQuery}'.` : 'Add your first storage box.'"
      />

      <!-- Grid view -->
      <div v-else-if="viewMode === 'grid'" class="pa-4">
        <v-row dense>
          <v-col v-for="box in boxes" :key="box.box_id" cols="12" sm="6" md="4" lg="3">
            <div class="box-card pa-4 h-100 d-flex flex-column">
              <div class="d-flex align-start justify-space-between ga-3 mb-3">
                <div class="qr-thumb flex-shrink-0">
                  <img
                    v-if="qrCache[box.box_id]"
                    :src="qrCache[box.box_id]"
                    :alt="box.box_code || box.box_label"
                    class="qr-img"
                  />
                  <v-icon v-else size="24" color="#a1a1aa">mdi-qrcode</v-icon>
                </div>
                <StatusBadge :label="box.box_size || 'Std'" variant="subtle" />
              </div>

              <div class="box-title text-truncate" :title="box.box_label">{{ box.box_label }}</div>
              <div class="box-code tabular-nums mb-3">{{ box.box_code || `BOX-${box.box_id}` }}</div>

              <div class="d-flex align-center justify-space-between pt-2 mt-auto border-top-hairline">
                <span class="text-caption text-medium-emphasis tabular-nums">
                  {{ box.component_count || 0 }} items
                </span>
                <div class="d-flex ga-1">
                  <v-btn size="x-small" variant="text" icon="mdi-pencil-outline" :aria-label="`Edit ${box.box_label}`" title="Edit" @click="openEditDialog(box)" />
                  <v-btn size="x-small" variant="text" icon="mdi-delete-outline" :aria-label="`Delete ${box.box_label}`" title="Delete" @click="openDeleteDialog(box)" />
                </div>
              </div>
            </div>
          </v-col>
        </v-row>
      </div>

      <!-- List view -->
      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th>Box Label</th>
            <th>Code</th>
            <th>Size</th>
            <th class="text-right">Components</th>
            <th class="text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="box in boxes" :key="box.box_id">
            <td class="font-weight-medium">{{ box.box_label }}</td>
            <td class="text-medium-emphasis tabular-nums">{{ box.box_code || '—' }}</td>
            <td><StatusBadge :label="box.box_size || 'Std'" variant="subtle" /></td>
            <td class="text-right tabular-nums">{{ box.component_count || 0 }}</td>
            <td class="text-right">
              <v-btn size="x-small" variant="text" icon="mdi-pencil-outline" :aria-label="`Edit ${box.box_label}`" title="Edit" @click="openEditDialog(box)" />
              <v-btn size="x-small" variant="text" icon="mdi-delete-outline" :aria-label="`Delete ${box.box_label}`" title="Delete" @click="openDeleteDialog(box)" />
            </td>
          </tr>
        </tbody>
      </v-table>

      <div v-if="totalPages > 1" class="d-flex align-center justify-space-between px-4 py-3 border-top-hairline">
        <span class="text-caption text-medium-emphasis tabular-nums">
          Page {{ page }} of {{ totalPages }} ({{ boxStore.totalItems }} boxes)
        </span>
        <v-pagination
          v-model="page"
          :length="totalPages"
          density="compact"
          :total-visible="5"
          @update:model-value="loadBoxes"
        />
      </div>
    </v-card>

    <BoxFormDialog
      v-model="formDialog"
      :box="selectedBox"
      :mode="formMode"
      @saved="handleSaved"
    />
    <DeleteConfirmDialog
      v-model="deleteDialog"
      :item-name="selectedBox?.box_label"
      item-type="box"
      @confirm="confirmDelete"
    />

    <v-snackbar v-model="showSnackbar" color="primary" :timeout="3000" location="bottom right">
      {{ snackbarText }}
    </v-snackbar>
  </v-container>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import QRCode from 'qrcode'
import { useBoxStore } from '@/stores/boxStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import KpiCard from '@/components/ui/KpiCard.vue'
import DataToolbar from '@/components/ui/DataToolbar.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonRows from '@/components/ui/SkeletonRows.vue'
import BoxFormDialog from '@/components/dialogs/BoxFormDialog.vue'
import DeleteConfirmDialog from '@/components/dialogs/DeleteConfirmDialog.vue'
import { useSettingsStore } from '@/stores/settingsStore'

const boxStore = useBoxStore()
const settingsStore = useSettingsStore()

const page = ref(1)
const itemsPerPage = computed(() => settingsStore.itemsPerPage || 16)
const searchQuery = ref('')
const viewMode = ref('grid')
const qrCache = ref({})

const ensureQrCodes = async () => {
  for (const box of boxes.value) {
    const id = box.box_id
    if (!id || qrCache.value[id]) continue
    try {
      qrCache.value[id] = await QRCode.toDataURL(
        JSON.stringify({ type: 'Container', id }),
        { width: 120, margin: 1, color: { dark: '#000000', light: '#FFFFFF' } }
      )
    } catch {
      // leave icon fallback
    }
  }
}

const formDialog = ref(false)
const formMode = ref('add')
const deleteDialog = ref(false)
const selectedBox = ref(null)
const showSnackbar = ref(false)
const snackbarText = ref('')

const boxes = computed(() => boxStore.boxes)
watch(boxes, ensureQrCodes, { immediate: true })
const totalPages = computed(() => Math.max(1, Math.ceil((boxStore.totalItems || 0) / itemsPerPage.value)))

const loadBoxes = () =>
  boxStore.fetchBoxes({
    page: page.value,
    page_size: itemsPerPage.value,
    search: searchQuery.value || undefined,
  })

const onSearch = () => {
  page.value = 1
  loadBoxes()
}

const openAddDialog = () => {
  selectedBox.value = null
  formMode.value = 'add'
  formDialog.value = true
}

const openEditDialog = (box) => {
  selectedBox.value = box
  formMode.value = 'edit'
  formDialog.value = true
}

const openDeleteDialog = (box) => {
  selectedBox.value = box
  deleteDialog.value = true
}

const handleSaved = async () => {
  formDialog.value = false
  snackbarText.value = formMode.value === 'add' ? 'Box added' : 'Box updated'
  showSnackbar.value = true
  await loadBoxes()
}

const confirmDelete = async () => {
  if (!selectedBox.value) return
  try {
    await boxStore.deleteBox(selectedBox.value.box_id)
    deleteDialog.value = false
    snackbarText.value = 'Box deleted'
    showSnackbar.value = true
    await loadBoxes()
  } catch (err) {
    snackbarText.value = err.message || 'Failed to delete box'
    showSnackbar.value = true
  }
}

onMounted(loadBoxes)
</script>

<style scoped>
.box-card {
  border: 1px solid #e4e4e7;
  border-radius: 6px;
  background: #ffffff;
  transition: border-color 0.15s ease;
}

.box-card:hover {
  border-color: #a1a1aa;
}

.qr-thumb {
  width: 52px;
  height: 52px;
  border: 1px solid #e4e4e7;
  border-radius: 4px;
  background: #fafafa;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.qr-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.box-title {
  font-size: 14px;
  font-weight: 600;
  color: #09090b;
}

.box-code {
  font-size: 12px;
  color: #71717a;
}

.border-top-hairline {
  border-top: 1px solid #f4f4f5;
}
</style>
