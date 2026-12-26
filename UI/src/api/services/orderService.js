import apiClient from '../config'

export default {
  getOrders(params = {}) {
    return apiClient.get('/orders', { params })
  },

  getOrderById(id) {
    return apiClient.get(`/orders/${id}`)
  },

  createOrder(data) {
    return apiClient.post('/orders', data)
  },

  updateOrder(id, data) {
    return apiClient.patch(`/orders/${id}`, data)
  },

  deleteOrder(id) {
    return apiClient.delete(`/orders/${id}`)
  },

  getOrdersMeta() {
    return apiClient.get('/orders/meta')
  }
}
