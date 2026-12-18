import http, { TOKEN_KEY } from './http'

export type ResourceKind = 'ppt' | 'pdf' | 'doc' | 'video' | 'link' | 'other'

export interface ResourceItem {
  id: number
  course_id: number
  course_name: string
  title: string
  kind: string
  url: string
  description: string
  created_at: string
  author_name: string
}

export interface ResourcePayload {
  title: string
  kind?: string
  url: string
  description?: string
}

/** 课程资料接口：教师登记外链，学生在已选课里查看 */
export const resourceApi = {
  list: (courseId: number) => http.get<ResourceItem[]>(`/courses/${courseId}/resources`),
  create: (courseId: number, payload: ResourcePayload) =>
    http.post<ResourceItem>(`/courses/${courseId}/resources`, payload),
  bulk: (courseId: number, items: ResourcePayload[]) =>
    http.post<ResourceItem[]>(`/courses/${courseId}/resources/bulk`, { items }),
  update: (id: number, payload: Partial<ResourcePayload>) =>
    http.patch<ResourceItem>(`/resources/${id}`, payload),
  remove: (id: number) => http.delete(`/resources/${id}`),
  /** 站内中转下载地址：新窗口打开带不了请求头，用 ?token= 兜底 */
  downloadUrl: (id: number) => {
    const token = localStorage.getItem(TOKEN_KEY) ?? ''
    return `/api/v1/resources/${id}/download?token=${encodeURIComponent(token)}`
  },
}

export const RESOURCE_KINDS: { value: ResourceKind; label: string }[] = [
  { value: 'ppt', label: '课件 PPT' },
  { value: 'pdf', label: '教材 / PDF' },
  { value: 'doc', label: '教案 / 文档' },
  { value: 'video', label: '视频' },
  { value: 'link', label: '其他链接' },
  { value: 'other', label: '其它' },
]

export const KIND_LABEL: Record<string, string> = {
  ppt: '课件 PPT',
  pdf: '教材 PDF',
  doc: '教案文档',
  video: '视频',
  link: '链接',
  other: '其它',
}