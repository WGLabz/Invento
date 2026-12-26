import apiClient from '../config'

export default {
  getProjects(params = {}) {
    return apiClient.get('/projects', { params })
  },

  getProjectsMeta() {
    return apiClient.get('/projects/meta')
  },

  createProject(data) {
    return apiClient.post('/projects', data)
  },

  updateProject(id, data) {
    return apiClient.patch(`/projects/${id}`, data)
  },

  deleteProject(projectId) {
    return apiClient.delete(`/projects/${projectId}`)
  },

  getProjectById(id) {
    return apiClient.get(`/projects/${id}`)
  },

  getVideoByProjectId(projectId) {
    return apiClient.get(`/projects/${projectId}/video`)
  },

  getVideoTimeline(projectId) {
    return apiClient.get(`/projects/${projectId}/video/timeline`)
  },

  updateVideo(projectId, data) {
    return apiClient.put(`/projects/${projectId}/video`, data)
  },

  updateVideoStatus(videoId, data) {
    return apiClient.post(`/projects/videos/${videoId}/status`, data)
  },

  getComponentsUsed(projectId) {
    return apiClient.get(`/projects/${projectId}/components`)
  },

  getAvailableComponents(params) {
    return apiClient.get('/components', { params })
  },

  addComponentToProject(projectId, componentId, quantityUsed) {
    return apiClient.post(`/projects/${projectId}/components`, {
      component_id: componentId,
      quantity_used: quantityUsed
    })
  }
}
