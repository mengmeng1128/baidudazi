import axios, { AxiosError } from 'axios'
import { ElMessage } from 'element-plus'

/** 后端统一错误体，见 docs/api.md */
export interface ApiErrorBody {
  code: string
  message: string
  detail?: unknown
}

/** token 存储键，与 stores/user.ts 保持一致（演示版存 localStorage） */
export const TOKEN_KEY = 'jw_token'
export const USER_KEY = 'jw_user'

const http = axios.create({
  baseURL: '/api/v1',
  timeout: 20000,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    const status = error.response?.status
    const body = error.response?.data
    const message = body?.message ?? (status ? '请求失败，请稍后重试' : '网络异常，请检查后端是否启动')

    if (status === 401) {
      // 登录态失效：清本地会话并回登录页（不在此处 import store，避免循环依赖）
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
      if (!window.location.hash.startsWith('#/login')) {
        window.location.hash = '#/login'
      }
      ElMessage.error(message)
    } else if (status === 403) {
      ElMessage.error(message)
      if (!window.location.hash.startsWith('#/403')) {
        window.location.hash = '#/403'
      }
    } else {
      ElMessage.error(message)
    }

    return Promise.reject(error)
  },
)

export default http