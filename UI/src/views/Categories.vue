<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Categories"
      subtitle="Groupings for electronic components"
    >
      <template #actions>
        <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openAddDialog">
          Add category
        </v-btn>
      </template>
    </PageHeader>

    <div class="inline-stats mb-3">
      <span class="inline-stat"><strong class="font-mono">{{ categoryStore.totalCategories }}</strong> categories</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono text-success">{{ categoryStore.activeCategories }}</strong> active</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ categoryStore.emptyCategories }}</strong> empty</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ categoryStore.totalComponents }}</strong> components</span>
    </div>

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

      <v-table v-else density="compact">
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

  </v-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useCategoryStore } from '@/stores/categoryStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import DataToolbar from '@/components/ui/DataToolbar.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonRows from '@/components/ui/SkeletonRows.vue'
import CategoryFormDialog from '@/components/dialogs/CategoryFormDialog.vue'
import DeleteConfirmDialog from '@/components/dialogs/DeleteConfirmDialog.vue'
import { useSettingsStore } from '@/stores/settingsStore'
import { useNotification } from '@/composables/useNotification'

const categoryStore = useCategoryStore()
const settingsStore = useSettingsStore()

const page = ref(1)
const itemsPerPage = computed(() => settingsStore.itemsPerPage || 15)
const searchQuery = ref('')

const formDialog = ref(false)
const formMode = ref('add')
const deleteDialog = ref(false)
const selectedCategory = ref(null)
const { success, error } = useNotification()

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
  success(formMode.value === 'add' ? 'Category added' : 'Category updated')
  await loadCategories()
}

const confirmDelete = async () => {
  if (!selectedCategory.value) return
  try {
    await categoryStore.deleteCategory(selectedCategory.value.category_id)
    deleteDialog.value = false
    success('Category deleted')
    await loadCategories()
  } catch (err) {
    error(err.response?.data?.detail || err.message || 'Failed to delete category')
  }
}

onMounted(loadCategories)
</script>

<style scoped>
.border-top-hairline {
  border-top: 1px solid var(--border-hairline);
}
</style>
