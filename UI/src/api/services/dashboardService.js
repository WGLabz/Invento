import apiClient from '../config'

export default {
  getStats() {
    return apiClient.get('/dashboard/stats')
  },

  getTopComponents() {
    return apiClient.get('/dashboard/top-components')
  },

  getCategories() {
    return apiClient.get('/dashboard/categories')
  },

  getTrends() {
    return apiClient.get('/dashboard/trend')
  },

  getActivities(limit = 10) {
    return apiClient.get('/dashboard/activities', { params: { limit } })
  }
}
