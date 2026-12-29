import { ref, computed } from 'vue'
import { useSettingsStore } from '@/stores/settingsStore'

/**
 * Generic base store composable for CRUD operations
 * @param {string} storeName - Name of the store (for debugging)
 * @param {object} apiService - API service with CRUD methods
 * @param {object} options - Configuration options
 */
export function useBaseStore(storeName, apiService, options = {}) {
  const {
    cacheTimeout: defaultCacheTimeout = 5 * 60 * 1000,
    defaultItemsPerPage = 10,
    itemName = 'item',
    pluralItemName = 'items'
  } = options

  const items = ref([])
  const loading = ref(false)
  const error = ref(null)
  const lastFetched = ref(null)

  const totalItems = ref(0)
  const itemsPerPage = ref(defaultItemsPerPage)
  const currentPage = ref(1)
  const search = ref('')

  const isCacheValid = computed(() => {
    if (!lastFetched.value) return false
    const settings = useSettingsStore()
    const timeoutMs = (settings.cacheTimeout ? settings.cacheTimeout * 60 * 1000 : defaultCacheTimeout)
    return Date.now() - lastFetched.value < timeoutMs
  })

  const getItemId = (item) => item?.component_id ?? item?.id

  async function fetchItems(fetchOptions = {}, forceRefresh = false) {
    const {
      page = 1,
      itemsPerPage: perPage = defaultItemsPerPage,
      search: searchTerm = '',
      extraParams = {}
    } = fetchOptions

    if (!forceRefresh && isCacheValid.value && !searchTerm && page === currentPage.value && perPage === itemsPerPage.value && !Object.keys(extraParams).length) {
      return { items: items.value, total: totalItems.value }
    }

    const params = {
      page,
      page_size: Math.min(Math.max(Number(perPage) || defaultItemsPerPage, 1), 200),
      ...extraParams,
    }

    if (searchTerm) {
      params.search = searchTerm
    }

    loading.value = true
    error.value = null

    try {
      const data = await apiService.getItems(params)

      if (Array.isArray(data)) {
        items.value = data
        totalItems.value = data[0]?.totalitems ?? data.length
      } else {
        items.value = data?.items || data?.data || []
        totalItems.value = data?.total ?? data?.totalCount ?? items.value.length
      }

      currentPage.value = page
      itemsPerPage.value = perPage
      search.value = searchTerm
      lastFetched.value = Date.now()

      return { items: items.value, total: totalItems.value }
    } catch (err) {
      const errorMessage = err.response?.data?.detail || err.response?.data?.message || err.message || `Failed to fetch ${pluralItemName}`
      error.value = errorMessage
      console.error(`[${storeName}] Fetch error:`, err)
      throw new Error(errorMessage)
    } finally {
      loading.value = false
    }
  }

  async function createItem(itemData) {
    loading.value = true
    error.value = null

    try {
      const newItem = await apiService.createItem(itemData)
      items.value.unshift(newItem)
      totalItems.value++
      lastFetched.value = Date.now()
      return newItem
    } catch (err) {
      const errorMessage = err.response?.data?.detail || err.response?.data?.message || err.message || `Failed to create ${itemName}`
      error.value = errorMessage
      console.error(`[${storeName}] Create error:`, err)
      throw new Error(errorMessage)
    } finally {
      loading.value = false
    }
  }

  async function updateItem(id, itemData) {
    loading.value = true
    error.value = null

    try {
      const updatedItem = await apiService.updateItem(id, itemData)
      const index = items.value.findIndex(item => getItemId(item) === id)
      if (index !== -1) {
        items.value[index] = updatedItem
      }
      lastFetched.value = Date.now()
      return updatedItem
    } catch (err) {
      const errorMessage = err.response?.data?.detail || err.response?.data?.message || err.message || `Failed to update ${itemName}`
      error.value = errorMessage
      console.error(`[${storeName}] Update error:`, err)
      throw new Error(errorMessage)
    } finally {
      loading.value = false
    }
  }

  async function deleteItem(id) {
    loading.value = true
    error.value = null

    try {
      await apiService.deleteItem(id)
      items.value = items.value.filter(item => getItemId(item) !== id)
      totalItems.value = Math.max(0, totalItems.value - 1)
      lastFetched.value = Date.now()
    } catch (err) {
      const errorMessage = err.response?.data?.detail || err.response?.data?.message || err.message || `Failed to delete ${itemName}`
      error.value = errorMessage
      console.error(`[${storeName}] Delete error:`, err)
      throw new Error(errorMessage)
    } finally {
      loading.value = false
    }
  }

  function clearCache() {
    items.value = []
    totalItems.value = 0
    lastFetched.value = null
    currentPage.value = 1
    search.value = ''
  }

  return {
    items,
    loading,
    error,
    totalItems,
    itemsPerPage,
    currentPage,
    search,
    isCacheValid,
    fetchItems,
    createItem,
    updateItem,
    deleteItem,
    clearCache
  }
}
