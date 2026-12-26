import apiClient from '../config'

export default {
  getCategories(params = {}) {
    return apiClient.get('/categories', { params })
  },

  getCategoryById(id) {
    return apiClient.get(`/categories/${id}`)
  },

  createCategory(data) {
    return apiClient.post('/categories', data)
  },

  updateCategory(id, data) {
    return apiClient.patch(`/categories/${id}`, data)
  },

  deleteCategory(id) {
    return apiClient.delete(`/categories/${id}`)
  },

  getCategoryMetadata() {
    return apiClient.get('/categories/meta')
  }
}
