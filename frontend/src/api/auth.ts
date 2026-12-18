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

export interface PublicDicts {
  depts: { id: number; code: string; name: string }[]
  majors: { id: number; dept_id: number; code: string; name: string }[]
}

export interface RegisterPayload {
  role: 'student' | 'teacher'
  username: string
  real_name: string
  password: string
  email?: string
  major_id?: number | null
  grade_year?: number | null
  class_name?: string
  dept_id?: number | null
  title?: string
}

/** 认证与基础数据接口，路径与 docs/api.md 一一对应 */
export const authApi = {
  login: (payload: LoginPayload) => http.post<LoginResult>('/auth/login', payload),
  /** 学生 / 教师自助注册：成功后直接返回 JWT，前端不必再跳登录页 */
  register: (payload: RegisterPayload) => http.post<LoginResult>('/auth/register', payload),
  me: () => http.get<UserInfo>('/auth/me'),
  changePassword: (payload: ChangePasswordPayload) => http.post('/auth/change-password', payload),
  logout: () => http.post('/auth/logout'),
  dicts: () => http.get<Dicts>('/meta/dicts'),
  /** 注册页专用：登录前也要拿到院系/专业下拉，故单独开放 */
  publicDicts: () => http.get<PublicDicts>('/meta/public-dicts'),
  health: () => http.get<{ db: string; ai: string; version: string }>('/meta/health'),
}