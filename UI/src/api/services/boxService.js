import apiClient from '../config'

export default {
  getBoxes(params = {}) {
    return apiClient.get('/boxes', { params })
  },

  getBoxesMeta() {
    return apiClient.get('/boxes/meta')
  },

  getNextBoxId() {
    return apiClient.get('/boxes/next-id')
  },

  createBox(data) {
    return apiClient.post('/boxes', data)
  },

  updateBox(id, data) {
    return apiClient.patch(`/boxes/${id}`, data)
  },

  deleteBox(id) {
    return apiClient.delete(`/boxes/${id}`)
  }
}
