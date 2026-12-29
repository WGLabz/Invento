import axios from 'axios'

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json'
  },
  timeout: 30000
})

// Request interceptor
apiClient.interceptors.request.use(
  config => {
    const apiKey = typeof localStorage !== 'undefined' ? localStorage.getItem('invento_api_key') : null
    if (apiKey) {
      config.headers['X-API-Key'] = apiKey
    }
    if (config.params) {
      const p = { ...config.params }
      if ('pageNo' in p) {
        p.page ??= p.pageNo
        delete p.pageNo
      }
      if ('pageSize' in p) {
        p.page_size ??= p.pageSize
        delete p.pageSize
      }
      if ('page_size' in p) {
        p.page_size = Math.min(Math.max(Number(p.page_size) || 25, 1), 200)
      }
      config.params = p
    }
    return config
  },
  error => {
    console.error('Request Error:', error)
    return Promise.reject(error)
  }
)

// Response interceptor
apiClient.interceptors.response.use(
  response => {
    // Log responses in development
    if (import.meta.env.VITE_ENABLE_CONSOLE_LOGS === 'true') {
      // console.log('API Response:', response.status, response.config.url)
    }
    return response.data
  },
  error => {
    console.error('Response Error:', error.response?.status, error.message)
    
    // Handle common errors
    if (error.response) {
      switch (error.response.status) {
        case 401:
          if (typeof window !== 'undefined' && !error.config?.url?.includes('/auth/')) {
            window.dispatchEvent(new CustomEvent('invento:auth-required'))
          }
          break
        case 404:
          console.error('Resource not found')
          break
        case 500:
          console.error('Server error')
          break
        case 503:
          console.error('Service unavailable')
          break
      }
    }
    
    return Promise.reject(error)
  }
)

export default apiClient
