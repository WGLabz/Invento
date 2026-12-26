import apiClient from '../config'

export default {
  getStocks(params = {}) {
    return apiClient.get('/components', { params })
  },

  createStock(data) {
    return apiClient.post('/components', data)
  },

  updateStock(id, data) {
    return apiClient.patch(`/components/${id}`, data)
  },

  deleteStock(id) {
    return apiClient.delete(`/components/${id}`)
  },

  getStockById(id) {
    return apiClient.get(`/components/${id}`)
  },

  getStockGist() {
    return apiClient.get('/components/gist')
  },

  getAllComponents() {
    return apiClient.get('/components', { params: { page_size: 200 } })
  },

  getPurchaseHistory(componentId) {
    return apiClient.get(`/components/${componentId}/purchase-history`)
  },

  getProjectUsage(componentId) {
    return apiClient.get(`/components/${componentId}/project-usage`)
  },

  getGeneralUsage(componentId) {
    return apiClient.get(`/components/${componentId}/general-usage`)
  },

  addGeneralUsage(componentId, data) {
    return apiClient.post(`/components/${componentId}/general-usage`, data)
  },

  updateComponent(componentId, updateData) {
    return apiClient.patch(`/components/${componentId}`, updateData)
  },

  createComponent(componentData) {
    return apiClient.post('/components', {
      name: componentData.name,
      category_id: componentData.category_id,
      box_id: componentData.box_id || null,
      description: componentData.description || '',
      image_content_base64: componentData.image_content,
      image_type: componentData.image_type,
      imaeg_name: componentData.imaeg_name
    })
  }
}
