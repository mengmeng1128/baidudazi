import http from './http'
import type { UserInfo } from '@/stores/user'

export interface LoginPayload {
  username: string
  password: string
}

export interface LoginResult {
  access_token: string
  token_type: string
  user: UserInfo
}

export interface ChangePasswordPayload {
  old_password: string
  new_password: string
}

export interface Dicts {
  depts: { id: number; code: string; name: string }[]
  majors: { id: number; dept_id: number; code: string; name: string }[]
  semesters: string[]
}

/** 认证与基础数据接口，路径与 docs/api.md 一一对应 */
export const authApi = {
  login: (payload: LoginPayload) => http.post<LoginResult>('/auth/login', payload),
  me: () => http.get<UserInfo>('/auth/me'),
  changePassword: (payload: ChangePasswordPayload) => http.post('/auth/change-password', payload),
  logout: () => http.post('/auth/logout'),
  dicts: () => http.get<Dicts>('/meta/dicts'),
  health: () => http.get<{ db: string; ai: string; version: string }>('/meta/health'),
}