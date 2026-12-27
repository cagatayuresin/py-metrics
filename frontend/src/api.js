import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Attach JWT token to every request if available
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle error responses globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    if (status === 401) {
      localStorage.removeItem('token')
      if (
        window.location.pathname !== '/login' &&
        window.location.pathname !== '/register'
      ) {
        window.location.href = '/login'
      }
    } else if (status === 429) {
      error.message = 'Too many requests. Please wait a moment and try again.'
    }
    return Promise.reject(error)
  }
)

// ─── Analysis ────────────────────────────────────

export const createAnalysis = (data) =>
  api.post('/analyses', data).then((r) => r.data)

export const createBatchAnalyses = (data) =>
  api.post('/analyses/batch', data, { timeout: 120000 }).then((r) => r.data)

export const getAnalyses = (skip = 0, limit = 50, params = {}) =>
  api.get('/analyses', { params: { skip, limit, ...params } }).then((r) => r.data)

export const getActiveProgress = (limit = 20) =>
  api.get('/analyses/active-progress', { params: { limit } }).then((r) => r.data)

export const getAnalysis = (id) =>
  api.get(`/analyses/${id}`).then((r) => r.data)

export const deleteAnalysis = (id) =>
  api.delete(`/analyses/${id}`)

export const rerunAnalysis = (id) =>
  api.post(`/analyses/${id}/rerun`).then((r) => r.data)

export const getAnalysisLogs = (id) =>
  api.get(`/analyses/${id}/logs`).then((r) => r.data)

// ─── Metrics ─────────────────────────────────────

export const getFileMetrics = (id, params = {}) =>
  api.get(`/analyses/${id}/metrics/files`, { params }).then((r) => r.data)

export const getClassMetrics = (id, params = {}) =>
  api.get(`/analyses/${id}/metrics/classes`, { params }).then((r) => r.data)

export const getFunctionMetrics = (id, params = {}) =>
  api.get(`/analyses/${id}/metrics/functions`, { params }).then((r) => r.data)

export const getSummary = (id) =>
  api.get(`/analyses/${id}/metrics/summary`).then((r) => r.data)

// ─── Download ────────────────────────────────────

export const getDownloadUrl = (id, type) =>
  `/api/analyses/${id}/download/${type}`

// ─── SSE Stream ──────────────────────────────────

export const createProgressStream = (analysisId) => {
  return new EventSource(`/api/analyses/${analysisId}/stream`)
}

export default api
