<template>
  <v-dialog v-model="open" max-width="560" content-class="cmd-dialog">
    <v-card class="cmd-card" elevation="0">
      <div class="cmd-input-wrap">
        <v-icon size="18" class="cmd-search-icon">mdi-magnify</v-icon>
        <input
          ref="inputRef"
          v-model="query"
          type="text"
          class="cmd-input"
          placeholder="Search components, boxes, projects, vendors..."
          @keydown.esc="open = false"
          @keydown.down.prevent="moveSelection(1)"
          @keydown.up.prevent="moveSelection(-1)"
          @keydown.enter.prevent="activateSelected"
        />
        <span class="cmd-kbd">Esc</span>
      </div>

      <v-divider />

      <div class="cmd-results" role="listbox" aria-label="Search results">
        <div v-if="loading" class="cmd-empty">Searching...</div>
        <div v-else-if="searchError" class="cmd-empty">{{ searchError }}</div>
        <div v-else-if="flatItems.length === 0" class="cmd-empty">No matches for "{{ query }}"</div>
        <template v-else>
          <div
            v-for="(item, idx) in flatItems"
            :key="`${item.group}-${item.to || item.action}-${item.title}`"
            class="cmd-row"
            role="option"
            :aria-selected="idx === activeIdx"
            :class="{ 'cmd-row--active': idx === activeIdx }"
            @mouseenter="activeIdx = idx"
            @click="activateItem(item)"
          >
            <v-icon size="16" class="cmd-row-icon">{{ item.icon }}</v-icon>
            <div class="cmd-row-text">
              <div class="cmd-row-title">{{ item.title }}</div>
              <div v-if="item.subtitle" class="cmd-row-sub">{{ item.subtitle }}</div>
            </div>
            <span class="cmd-row-group">{{ item.group }}</span>
          </div>
        </template>
      </div>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import stockService from '@/api/services/stockService'
import boxService from '@/api/services/boxService'
import projectService from '@/api/services/projectService'
import vendorService from '@/api/services/vendorService'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue', 'quick-add'])

const router = useRouter()
const query = ref('')
const loading = ref(false)
const searchError = ref('')
const activeIdx = ref(0)
const inputRef = ref(null)
const remoteItems = ref([])
let timer = null
let requestSeq = 0

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const quickNav = [
  { group: 'Page', icon: 'mdi-view-dashboard-outline', title: 'Dashboard', to: '/' },
  { group: 'Page', icon: 'mdi-cube-outline', title: 'Components', to: '/components' },
  { group: 'Page', icon: 'mdi-shape-outline', title: 'Categories', to: '/categories' },
  { group: 'Page', icon: 'mdi-package-variant-closed', title: 'Storage Boxes', to: '/boxes' },
  { group: 'Page', icon: 'mdi-briefcase-outline', title: 'Projects', to: '/projects' },
  { group: 'Page', icon: 'mdi-account-group-outline', title: 'Vendors', to: '/vendors' },
  { group: 'Page', icon: 'mdi-cart-outline', title: 'Purchase Orders', to: '/orders' },
  { group: 'Action', icon: 'mdi-cart-plus', title: 'New Purchase Order', to: '/purchaseorder' },
  { group: 'Page', icon: 'mdi-cog-outline', title: 'Settings', to: '/settings' },
]

const flatItems = computed(() => {
  const raw = query.value.trim()
  const q = raw.toLowerCase()
  const navMatches = q
    ? quickNav.filter((n) => n.title.toLowerCase().includes(q))
    : quickNav
  const createItems = raw.length >= 2
    ? [
        { group: 'Create', icon: 'mdi-plus-box-outline', title: `Add component "${raw}"`, subtitle: 'Create new component (with image, box, category)', action: 'component', query: raw },
        { group: 'Create', icon: 'mdi-package-variant-plus', title: `Add storage box "${raw}"`, subtitle: 'Create new container with QR code', action: 'box', query: raw },
        { group: 'Create', icon: 'mdi-shape-plus-outline', title: `Add category "${raw}"`, subtitle: 'Create new component category', action: 'category', query: raw },
      ]
    : []
  return [...remoteItems.value, ...navMatches, ...createItems]
})

const fetchRemote = async (q) => {
  const seq = ++requestSeq
  searchError.value = ''
  if (!q || q.length < 2) {
    remoteItems.value = []
    loading.value = false
    return
  }
  loading.value = true
  try {
    const [comps, boxes, projects, vendors] = await Promise.all([
      stockService.getStocks({ search: q, page_size: 5 }),
      boxService.getBoxes({ search: q, page_size: 3 }),
      projectService.getProjects({ search: q, page_size: 3 }),
      vendorService.getVendors({ search: q, page_size: 3 }),
    ])
    if (seq !== requestSeq) return
    const results = []
    for (const c of comps?.items || []) {
      results.push({
        group: 'Component',
        icon: 'mdi-cube-outline',
        title: c.name,
        subtitle: `${c.stock} in stock · ${c.box_label || 'Unassigned'}`,
        to: `/components/${c.component_id ?? c.id}`,
      })
    }
    for (const b of boxes?.items || []) {
      results.push({
        group: 'Box',
        icon: 'mdi-package-variant-closed',
        title: b.box_label,
        subtitle: b.box_code || '',
        to: '/boxes',
      })
    }
    for (const p of projects?.items || []) {
      results.push({
        group: 'Project',
        icon: p.is_yt_project ? 'mdi-youtube' : 'mdi-briefcase-outline',
        title: p.project_name,
        subtitle: p.status || '',
        to: `/projects/${p.project_id}`,
      })
    }
    for (const v of vendors?.items || []) {
      results.push({
        group: 'Vendor',
        icon: 'mdi-store-outline',
        title: v.vendor_name,
        subtitle: v.contact_email || '',
        to: '/vendors',
      })
    }
    remoteItems.value = results
  } catch (err) {
    if (seq === requestSeq) {
      searchError.value = err?.message || 'Search failed. Please try again.'
    }
  } finally {
    if (seq === requestSeq) {
      loading.value = false
      activeIdx.value = 0
    }
  }
}

watch(query, (val) => {
  if (timer) clearTimeout(timer)
  activeIdx.value = 0
  timer = setTimeout(() => fetchRemote(val.trim()), 200)
})

watch(open, async (isOpen) => {
  if (isOpen) {
    query.value = ''
    remoteItems.value = []
    activeIdx.value = 0
    await nextTick()
    inputRef.value?.focus()
  }
})

const moveSelection = (delta) => {
  const len = flatItems.value.length
  if (!len) return
  activeIdx.value = (activeIdx.value + delta + len) % len
}

const activateItem = (item) => {
  open.value = false
  if (item.action) {
    emit('quick-add', { type: item.action, query: item.query || '' })
  } else if (item.to) {
    router.push(item.to)
  }
}

const activateSelected = () => {
  const item = flatItems.value[activeIdx.value]
  if (item) activateItem(item)
}

const onKeydown = (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    open.value = !open.value
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  if (timer) clearTimeout(timer)
})
</script>

<style scoped>
.cmd-card {
  background: var(--bg-surface) !important;
  border: 1px solid var(--border-hairline) !important;
  border-radius: 6px !important;
  overflow: hidden;
}

.cmd-input-wrap {
  display: flex;
  align-items: center;
  padding: 10px 14px;
  gap: 10px;
}

.cmd-search-icon {
  color: var(--ink-muted);
}

.cmd-input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 14px;
  color: var(--ink-primary);
}

.cmd-input::placeholder {
  color: var(--ink-muted);
}

.cmd-kbd {
  font-size: 11px;
  padding: 2px 6px;
  border: 1px solid var(--border-hairline);
  border-radius: 4px;
  color: var(--ink-muted);
}

.cmd-results {
  max-height: 360px;
  overflow-y: auto;
  padding: 6px;
}

.cmd-empty {
  padding: 24px 12px;
  text-align: center;
  font-size: 13px;
  color: var(--ink-muted);
}

.cmd-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 4px;
  cursor: pointer;
  color: var(--ink-primary);
}

.cmd-row--active {
  background: var(--bg-subtle);
}

.cmd-row-icon {
  color: var(--ink-secondary);
}

.cmd-row-text {
  flex: 1;
  min-width: 0;
}

.cmd-row-title {
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cmd-row-sub {
  font-size: 11px;
  color: var(--ink-muted);
}

.cmd-row-group {
  font-size: 10px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
}
</style>
