import http from './http'

export interface IdentityItem {
  id: number
  username: string
  real_name: string
  role: string
  reason: string | null
  status: string
  reject_reason: string | null
  created_at: string
  reviewed_at: string
}

export interface CommentItem {
  type: string
  id: number
  course_id: number
  course_name: string
  author_no: string
  author_name: string
  content: string
  hidden: boolean
  created_at: string
}

/** 管理员审核（批次3-4）：身份申请 + 班级评论 */
export const adminReviewApi = {
  identities: (status?: string) => http.get<IdentityItem[]>('/admin/identities', { params: { status } }),
  reviewIdentity: (id: number, approve: boolean, reason?: string | null) =>
    http.post<IdentityItem>(`/admin/identities/${id}/review`, { approve, reason: reason ?? null }),
  comments: (params?: { type?: string; keyword?: string; hidden?: boolean }) =>
    http.get<CommentItem[]>('/admin/comments', { params }),
  hideComment: (type: string, id: number, hidden: boolean) =>
    http.post<{ type: string; id: number; hidden: boolean }>('/admin/comments/hide', { type, id, hidden }),
}