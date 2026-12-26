import { defineStore } from "pinia";
import { ref } from "vue";
import categoryService from "@/api/services/categoryService";

export const useCategoryStore = defineStore("category", () => {
  const categories = ref([]);
  const totalItems = ref(0);
  const loading = ref(false);
  const error = ref(null);

  // Metadata refs
  const metadata = ref(null);
  const totalCategories = ref(0);
  const activeCategories = ref(0);
  const emptyCategories = ref(0);
  const totalComponents = ref(0);
  const recentAdditions = ref(0);
  const statistics = ref({});
  const timeline = ref({});
  const insights = ref({});

  const fetchCategories = async (params = {}) => {
    loading.value = true;
    error.value = null;
    try {
      const response = await categoryService.getCategories(params);
      categories.value = Array.isArray(response) ? response : response?.items || [];
      totalItems.value = Array.isArray(response) ? response.length : response?.total ?? categories.value.length;
      await fetchCategoryMetadata();
    } catch (err) {
      error.value = err;
    } finally {
      loading.value = false;
    }
  };

  const fetchCategoryMetadata = async () => {
    try {
      const response = await categoryService.getCategoryMetadata();
      const meta = Array.isArray(response) ? response[0] || {} : response || {};
      metadata.value = meta;
      const summary = meta.summary || meta;
      totalCategories.value = summary.total_categories ?? summary.totalCategories ?? 0;
      activeCategories.value = summary.active_categories ?? summary.activeCategories ?? 0;
      emptyCategories.value = summary.empty_categories ?? summary.emptyCategories ?? 0;
      totalComponents.value = summary.total_components ?? summary.totalComponents ?? 0;
      recentAdditions.value = summary.recent_additions ?? summary.recentAdditions ?? 0;

      statistics.value = meta.statistics || {};
      timeline.value = meta.timeline || {};
      insights.value = meta.insights || {};

      return meta;
    } catch {
      // Reset metadata on error
      totalCategories.value = 0;
      activeCategories.value = 0;
      emptyCategories.value = 0;
      totalComponents.value = 0;
      recentAdditions.value = 0;
      statistics.value = {};
      timeline.value = {};
      insights.value = {};
      return null;
    }
  };

  const allCategories = async () => {
    const res = await categoryService.getCategories({ page_size: 200 });
    const items = Array.isArray(res) ? res : res?.items || [];
    categories.value = items;
    return items;
  };

  const createCategory = async (categoryData) => {
    loading.value = true;
    error.value = null;
    try {
      const createdCategory = await categoryService.createCategory(categoryData);
      categories.value.push(createdCategory);
      totalItems.value++;
      return createdCategory;
    } catch (err) {
      error.value = err;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const updateCategory = async (id, categoryData) => {
    loading.value = true;
    error.value = null;
    try {
      const payload = {
        category_id: id,
        category_name: categoryData.category_name,
      };

      const updatedCategory = await categoryService.updateCategory(id, payload);

      // Update local list
      const index = categories.value.findIndex((c) => c.category_id === id);
      if (index !== -1) {
        categories.value[index] = { ...categories.value[index], ...updatedCategory };
      }

      return updatedCategory;
    } catch (err) {
      error.value = err;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const deleteCategory = async (id) => {
    const res = await categoryService.deleteCategory(id);
    return res;
  };

  const clearCache = () => {
    categories.value = [];
    metadata.value = null;
    totalCategories.value = 0;
    activeCategories.value = 0;
    emptyCategories.value = 0;
    totalComponents.value = 0;
    recentAdditions.value = 0;
    statistics.value = {};
    timeline.value = {};
    insights.value = {};
  };

  return {
    // Category data
    categories,
    totalItems,
    loading,
    error,
    
    // Metadata
    metadata,
    totalCategories,
    activeCategories,
    emptyCategories,
    totalComponents,
    recentAdditions,
    statistics,
    timeline,
    insights,
    
    // Methods
    fetchCategories,
    fetchCategoryMetadata,
    allCategories,
    createCategory,
    updateCategory,
    deleteCategory,
    clearCache,
  };
});
