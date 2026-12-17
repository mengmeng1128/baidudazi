import { defineStore } from 'pinia'
import { authApi } from '@/api/auth'
import { TOKEN_KEY, USER_KEY } from '@/api/http'

export type Role = 'student' | 'teacher' | 'admin'

export interface UserInfo {
  id: number
  username: string
  real_name: string
  role: Role
  profile_id: number | null
}

export const HOME_BY_ROLE: Record<Role, string> = {
  student: '/student/home',
  teacher: '/teacher/home',
  admin: '/admin/home',
}

function readCachedUser(): UserInfo | null {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as UserInfo
  } catch {
    localStorage.removeItem(USER_KEY)
    return null
  }
}

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) ?? '',
    user: readCachedUser(),
  }),

  getters: {
    isLoggedIn: (state): boolean => Boolean(state.token && state.user),
    role: (state): Role | null => state.user?.role ?? null,
    homePath: (state): string => (state.user ? HOME_BY_ROLE[state.user.role] : '/login'),
  },

  actions: {
    setSession(token: string, user: UserInfo) {
      this.token = token
      this.user = user
      localStorage.setItem(TOKEN_KEY, token)
      localStorage.setItem(USER_KEY, JSON.stringify(user))
    },

    clearSession() {
      this.token = ''
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    },

    async login(username: string, password: string): Promise<UserInfo> {
      const { data } = await authApi.login({ username, password })
      this.setSession(data.access_token, data.user)
      return data.user
    },

    /** 刷新页面后用 token 换最新用户信息，顺带验证登录态是否仍有效 */
    async refreshMe(): Promise<void> {
      const { data } = await authApi.me()
      this.user = data
      localStorage.setItem(USER_KEY, JSON.stringify(data))
    },

    async logout(): Promise<void> {
      try {
        await authApi.logout()
      } catch {
        // 无状态 JWT：服务端失败不影响本地登出
      }
      this.clearSession()
    },
  },
})