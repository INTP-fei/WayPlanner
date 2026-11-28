import axios from 'axios'
import { ElMessage } from 'element-plus'
import { xiaohongshuUrl } from './travelLinks'
const api = axios.create({baseURL: '/api/', timeout: 15000})
api.interceptors.request.use(config => {
  const token = localStorage.getItem('access')
  if (token && (!config.url?.startsWith('auth/') || config.url === 'auth/logout/')) config.headers.Authorization = `Bearer ${token}`
  return config
})
api.interceptors.response.use(response => response.config.responseType === 'blob' ? response : response.data.data, async error => {
  let message = error.response?.data?.message || '网络连接失败，请确认后端已启动'
  if (error.response?.data instanceof Blob) {
    try {message = JSON.parse(await error.response.data.text()).message} catch {}
  }
  if (!error.config?.silent) ElMessage.error(message)
  if (error.response?.status === 401 && localStorage.getItem('access') && !error.config?.url?.startsWith('auth/')) {
    localStorage.removeItem('access'); localStorage.removeItem('refresh')
    window.dispatchEvent(new Event('session-expired'))
  }
  return Promise.reject(error)
})
export default api
export const xhs = text => window.open(xiaohongshuUrl(text), '_blank', 'noopener,noreferrer')
export const imgError = event => {event.target.onerror = null; event.target.src = '/landscape.svg'}
export async function downloadTrip(trip) {
  const response = await api.get(`trips/${trip.id}/export/`, {responseType: 'blob'})
  const url = URL.createObjectURL(response.data)
  const link = document.createElement('a'); link.href = url; link.download = `${trip.title}.xlsx`; link.click(); URL.revokeObjectURL(url)
}
export async function upload(file) {
  const form = new FormData(); form.append('file', file)
  return api.post('upload/image/', form)
}
