import http from './http'

export interface Prestudy {
  id: number
  course_id: number
  course_name: string
  title: string
  content: string
  resource_url: string
  deadline: string
  created_at: string
  is_read: boolean
  read_at: string
  read_count: number
  class_size: number
}

export interface PrestudyPayload {
  title: string
  content: string
  resource_url?: string
  deadline?: string
}

export const prestudyApi = {
  /** 学生：跨课程的我的预习 */
  my: () => http.get<Prestudy[]>('/prestudies/my'),
  /** 课程维度：学生看已选课程，教师看自己的课 */
  byCourse: (courseId: number) => http.get<Prestudy[]>(`/courses/${courseId}/prestudies`),
  create: (courseId: number, payload: PrestudyPayload) =>
    http.post<Prestudy>(`/courses/${courseId}/prestudies`, payload),
  update: (id: number, payload: Partial<PrestudyPayload>) => http.patch<Prestudy>(`/prestudies/${id}`, payload),
  markRead: (id: number) =>
    http.post<{ prestudy_id: number; is_read: boolean; read_at: string }>(`/prestudies/${id}/read`),
}