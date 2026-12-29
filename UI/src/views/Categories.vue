<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Categories"
      :subtitle="`Organize components across ${categoryStore.totalCategories} categories`"
    >
      <template #actions>
        <v-btn color="primary" prepend-icon="mdi-plus" @click="openAddDialog">
          Add category
        </v-btn>
      </template>
    </PageHeader>

    <v-row dense class="mb-5">
      <v-col cols="6" md="3">
        <KpiCard
          label="Total categories"
          :value="categoryStore.totalCategories"
          meta="Defined groups"
          icon="mdi-shape-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Active"
          :value="categoryStore.activeCategories"
          meta="With components"
          icon="mdi-check-circle-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Empty"
          :value="categoryStore.emptyCategories"
          meta="No components"
          icon="mdi-close-circle-outline"
        />
      </v-col>
      <v-col cols="6" md="3">
        <KpiCard
          label="Components"
          :value="categoryStore.totalComponents"
          meta="Total categorized"
          icon="mdi-cube-outline"
        />
      </v-col>
    </v-row>

    <DataToolbar
      v-model="searchQuery"
      placeholder="Search categories by name..."
      @search="onSearch"
    />

    <v-card elevation="0">
      <SkeletonRows v-if="categoryStore.loading && categories.length === 0" :rows="8" />

      <EmptyState
        v-else-if="categories.length === 0"
        icon="mdi-shape-outline"
        title="No categories found"
        :description="searchQuery ? `No categories match '${searchQuery}'.` : 'Create your first category.'"
      />

      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th>Category</th>
            <th class="text-right">Components</th>
            <th>Status</th>
            <th class="text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="cat in categories" :key="cat.category_id">
            <td class="font-weight-medium">{{ cat.category_name }}</td>
            <td class="text-right tabular-nums">{{ cat.component_count || 0 }}</td>
            <td>
              <StatusBadge :label="(cat.component_count || 0) > 0 ? 'Active' : 'Empty'" dot />
            </td>
            <td class="text-right">
              <v-btn size="x-small" variant="text" icon="mdi-pencil-outline" :aria-label="`Edit ${cat.category_name}`" title="Edit" @click="openEditDialog(cat)" />
              <v-btn size="x-small" variant="text" icon="mdi-delete-outline" :aria-label="`Delete ${cat.category_name}`" title="Delete" @click="openDeleteDialog(cat)" />
            </td>
          </tr>
        </tbody>
      </v-table>

      <div v-if="totalPages > 1" class="d-flex align-center justify-space-between px-4 py-3 border-top-hairline">
        <span class="text-caption text-medium-emphasis tabular-nums">
          Page {{ page }} of {{ totalPages }} ({{ categoryStore.totalItems }} categories)
        </span>
        <v-pagination
          v-model="page"
          :length="totalPages"
          density="compact"
          :total-visible="5"
          @update:model-value="loadCategories"
        />
      </div>
    </v-card>

    <CategoryFormDialog
      v-model="formDialog"
      :category="selectedCategory"
      :mode="formMode"
      @saved="handleSaved"
    />
    <DeleteConfirmDialog
      v-model="deleteDialog"
      :item-name="selectedCategory?.category_name"
      item-type="category"
      @confirm="confirmDelete"
    />

    <v-snackbar v-model="showSnackbar" color="primary" :timeout="3000" location="bottom right">
      {{ snackbarText }}
    </v-snackbar>
  </v-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useCategoryStore } from '@/stores/categoryStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import KpiCard from '@/components/ui/KpiCard.vue'
import DataToolbar from '@/components/ui/DataToolbar.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonRows from '@/components/ui/SkeletonRows.vue'
import CategoryFormDialog from '@/components/dialogs/CategoryFormDialog.vue'
import DeleteConfirmDialog from '@/components/dialogs/DeleteConfirmDialog.vue'
import { useSettingsStore } from '@/stores/settingsStore'

const categoryStore = useCategoryStore()
const settingsStore = useSettingsStore()

const page = ref(1)
const itemsPerPage = computed(() => settingsStore.itemsPerPage || 15)
const searchQuery = ref('')

const formDialog = ref(false)
const formMode = ref('add')
const deleteDialog = ref(false)
const selectedCategory = ref(null)
const showSnackbar = ref(false)
const snackbarText = ref('')

const categories = computed(() => categoryStore.categories)
const totalPages = computed(() => Math.max(1, Math.ceil((categoryStore.totalItems || 0) / itemsPerPage.value)))

const loadCategories = () =>
  categoryStore.fetchCategories({
    page: page.value,
    page_size: itemsPerPage.value,
    search: searchQuery.value || undefined,
  })

const onSearch = () => {
  page.value = 1
  loadCategories()
}

const openAddDialog = () => {
  selectedCategory.value = null
  formMode.value = 'add'
  formDialog.value = true
}

const openEditDialog = (cat) => {
  selectedCategory.value = cat
  formMode.value = 'edit'
  formDialog.value = true
}

const openDeleteDialog = (cat) => {
  selectedCategory.value = cat
  deleteDialog.value = true
}

const handleSaved = async () => {
  formDialog.value = false
  snackbarText.value = formMode.value === 'add' ? 'Category added' : 'Category updated'
  showSnackbar.value = true
  await loadCategories()
}

const confirmDelete = async () => {
  if (!selectedCategory.value) return
  try {
    await categoryStore.deleteCategory(selectedCategory.value.category_id)
    deleteDialog.value = false
    snackbarText.value = 'Category deleted'
    showSnackbar.value = true
    await loadCategories()
  } catch (err) {
    snackbarText.value = err.response?.data?.detail || err.message || 'Failed to delete category'
    showSnackbar.value = true
  }
}

onMounted(loadCategories)
</script>

<style scoped>
.border-top-hairline {
  border-top: 1px solid #e4e4e7;
}
</style>
