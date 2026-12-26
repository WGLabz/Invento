import apiClient from '../config'

export default {
  getVendors(params = {}) {
    return apiClient.get('/vendors', { params })
  },

  getVendorsMeta() {
    return apiClient.get('/vendors/meta')
  },

  createVendor(data) {
    return apiClient.post('/vendors', data)
  },

  getVendorById(id) {
    return apiClient.get(`/vendors/${id}`)
  },

  updateVendor(id, data) {
    return apiClient.patch(`/vendors/${id}`, data)
  },

  deleteVendor(id) {
    return apiClient.delete(`/vendors/${id}`)
  }
}
