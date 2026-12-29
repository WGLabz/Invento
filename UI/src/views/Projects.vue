<template>
  <v-container fluid class="pa-6">
    <PageHeader
      title="Projects"
      subtitle="Builds and YouTube videos"
    >
      <template #actions>
        <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openAddDialog">
          Add project
        </v-btn>
      </template>
    </PageHeader>

    <div class="inline-stats mb-3">
      <span class="inline-stat"><strong class="font-mono">{{ projectStore.totalProjects }}</strong> projects</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono text-success">{{ projectStore.activeProjects }}</strong> active</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ projectStore.completedProjects }}</strong> completed</span>
      <span class="inline-sep" />
      <span class="inline-stat"><strong class="font-mono">{{ projectStore.youtubeProjects }}</strong> YouTube</span>
    </div>

    <DataToolbar
      v-model="searchQuery"
      placeholder="Search projects by name..."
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
      <SkeletonRows v-if="projectStore.loading && projects.length === 0" :rows="6" />

      <EmptyState
        v-else-if="projects.length === 0"
        icon="mdi-briefcase-outline"
        title="No projects found"
        :description="searchQuery ? `No projects match '${searchQuery}'.` : 'Create your first project.'"
      />

      <!-- Grid view -->
      <div v-else-if="viewMode === 'grid'" class="pa-4">
        <v-row dense>
          <v-col v-for="proj in projects" :key="proj.project_id" cols="12" sm="6" md="4" lg="3">
            <div class="proj-card pa-3 h-100 d-flex flex-column" @click="goToDetail(proj)">
              <div class="d-flex align-center justify-space-between ga-2 mb-2">
                <div class="proj-icon flex-shrink-0">
                  <v-icon size="15">
                    {{ proj.is_yt_project ? 'mdi-youtube' : 'mdi-briefcase-outline' }}
                  </v-icon>
                </div>
                <StatusBadge :label="formatStatus(proj.status)" :variant="projectStatusVariant(proj.status)" dot />
              </div>

              <div class="proj-title text-truncate" :title="proj.project_name">
                {{ proj.project_name }}
              </div>
              <p v-if="cleanDesc(proj)" class="proj-desc flex-grow-1 mb-2">
                {{ cleanDesc(proj) }}
              </p>
              <div v-else class="flex-grow-1" />

              <div class="d-flex align-center justify-space-between pt-2 mt-2 border-top-hairline text-caption text-medium-emphasis">
                <span class="font-mono">{{ formatDate(proj.start_date) }}</span>
                <v-icon v-if="proj.git_repository" size="14">mdi-github</v-icon>
              </div>
            </div>
          </v-col>
        </v-row>
      </div>

      <!-- List view -->
      <v-table v-else density="compact">
        <thead>
          <tr>
            <th>Project</th>
            <th>Type</th>
            <th>Status</th>
            <th>Start Date</th>
            <th class="text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="proj in projects"
            :key="proj.project_id"
            class="clickable-row"
            @click="goToDetail(proj)"
          >
            <td class="font-weight-medium">{{ proj.project_name }}</td>
            <td class="text-medium-emphasis">{{ proj.is_yt_project ? 'YouTube' : 'Build' }}</td>
            <td><StatusBadge :label="formatStatus(proj.status)" :variant="projectStatusVariant(proj.status)" dot /></td>
            <td class="text-medium-emphasis font-mono">{{ formatDate(proj.start_date) }}</td>
            <td class="text-right" @click.stop>
              <v-btn size="x-small" variant="text" icon="mdi-eye-outline" :aria-label="`View ${proj.project_name}`" title="View" @click="goToDetail(proj)" />
            </td>
          </tr>
        </tbody>
      </v-table>

      <div v-if="totalPages > 1" class="d-flex align-center justify-space-between px-4 py-3 border-top-hairline">
        <span class="text-caption text-medium-emphasis tabular-nums">
          Page {{ page }} of {{ totalPages }} ({{ projectStore.totalItems }} projects)
        </span>
        <v-pagination
          v-model="page"
          :length="totalPages"
          density="compact"
          :total-visible="5"
          @update:model-value="loadProjects"
        />
      </div>
    </v-card>

    <ProjectFormDialog
      v-model="formDialog"
      :project="selectedProject"
      :mode="formMode"
      @saved="handleSaved"
    />

  </v-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/projectStore'
import PageHeader from '@/components/ui/PageHeader.vue'
import DataToolbar from '@/components/ui/DataToolbar.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SkeletonRows from '@/components/ui/SkeletonRows.vue'
import ProjectFormDialog from '@/components/dialogs/ProjectFormDialog.vue'
import { useSettingsStore } from '@/stores/settingsStore'
import { useNotification } from '@/composables/useNotification'

const router = useRouter()
const projectStore = useProjectStore()
const settingsStore = useSettingsStore()

const page = ref(1)
const itemsPerPage = computed(() => settingsStore.itemsPerPage || 16)
const searchQuery = ref('')
const viewMode = ref('grid')

const formDialog = ref(false)
const formMode = ref('add')
const selectedProject = ref(null)
const { success } = useNotification()

const projects = computed(() => projectStore.projects)
const totalPages = computed(() => Math.max(1, Math.ceil((projectStore.totalItems || 0) / itemsPerPage.value)))

const formatStatus = (raw) => {
  const s = String(raw || 'Created').trim()
  return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase()
}

const projectStatusVariant = (raw) => {
  const s = String(raw || '').toLowerCase()
  if (['completed', 'complete', 'published'].includes(s)) return 'success'
  if (['in progress', 'testing', 'planning', 'active'].includes(s)) return 'warning'
  if (s === 'cancelled') return 'error'
  return 'subtle'
}

const cleanDesc = (proj) => {
  const text = stripHtml(proj?.description)
  if (!text) return ''
  if (text.toLowerCase() === String(proj?.project_name || '').trim().toLowerCase()) return ''
  return text
}

const formatDate = (d) =>
  d ? new Date(d).toLocaleDateString('en-IN', { year: 'numeric', month: 'short', day: 'numeric' }) : 'Not set'

const stripHtml = (raw) => {
  if (!raw) return ''
  return raw.replace(/<[^>]*>/g, ' ').replace(/&nbsp;/gi, ' ').replace(/\s+/g, ' ').trim()
}

const loadProjects = () =>
  projectStore.fetchProjects({
    page: page.value,
    page_size: itemsPerPage.value,
    search: searchQuery.value || undefined,
  })

const onSearch = () => {
  page.value = 1
  loadProjects()
}

const goToDetail = (proj) => router.push({ name: 'ProjectDetail', params: { id: proj.project_id } })

const openAddDialog = () => {
  selectedProject.value = null
  formMode.value = 'add'
  formDialog.value = true
}

const handleSaved = async () => {
  formDialog.value = false
  success('Project saved')
  await loadProjects()
}

onMounted(loadProjects)
</script>

<style scoped>
.proj-card {
  border: 1px solid var(--border-hairline);
  border-radius: 6px;
  background: var(--bg-surface);
  cursor: pointer;
  transition: border-color 0.15s ease;
}

.proj-card:hover {
  border-color: var(--border-strong);
}

.proj-icon {
  width: 32px;
  height: 32px;
  border: 1px solid var(--border-hairline);
  border-radius: 4px;
  background: var(--bg-canvas);
  display: flex;
  align-items: center;
  justify-content: center;
}

.proj-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--ink-primary);
  margin-bottom: 4px;
}

.proj-desc {
  font-size: 12px;
  color: var(--ink-muted);
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.clickable-row {
  cursor: pointer;
}

.border-top-hairline {
  border-top: 1px solid var(--border-hairline);
}
</style>
