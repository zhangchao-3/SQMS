import axios from 'axios'
import { useAuthStore } from '../stores/auth'

// 后端地址：开发环境指向本地 FastAPI，生产环境留空（同源）。
const BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

const request = axios.create({
  baseURL: BASE_URL,
  timeout: 10000,
})

// 请求拦截：自动注入 Bearer Token。
request.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.state.token) {
    config.headers['Authorization'] = `Bearer ${auth.state.token}`
  }
  return config
})

// 响应拦截：401 自动清除登录态并跳回登录页。
request.interceptors.response.use(
  (res) => res.data,
  (err) => {
    if (err.response?.status === 401) {
      const auth = useAuthStore()
      auth.clearAuth()
      // 避免循环跳转：只有不在登录页时才跳转。
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(err)
  },
)

export default request
