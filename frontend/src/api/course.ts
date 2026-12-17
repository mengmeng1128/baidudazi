import http from './http'

export type CourseStatus = 'draft' | 'pending' | 'approved' | 'rejected' | 'archived'

export interface Course {
  id: number
  code: string
  name: string
  dept_id: number
  dept_name: string
  teacher_id: number
  teacher_name: string
  semester: string
  credit: number
  hours: number
  capacity: number
  enrolled: number
  remain: number
  status: CourseStatus
  reject_reason: string | null
  description: string | null
  schedule_text: string | null
  is_enrolled: boolean
  can_enroll: boolean
}

export interface CourseCreatePayload {
  code: string
  name: string
  dept_id: number
  semester: string
  credit: number
  hours: number
  capacity: number
  description?: string | null
  schedule_text?: string | null
  submit?: boolean
}

export interface EnrollmentItem {
  enrollment_id: number
  course_id: number
  code: string
  name: string
  credit: number
  teacher_name: string
  semester: string
  schedule_text: string | null
  status: string
  selected_at: string
}

export interface AuditItem {
  course_id: number
  code: string
  name: string
  teacher_name: string
  credit: number
  capacity: number
  enrolled: number
  semester: string
  created_at: string
}

export interface CourseStudent {
  student_id: number
  student_no: string
  name: string
  class_name: string
  major_name: string
  enrolled_at: string
}

export interface CourseQuery {
  semester?: string
  keyword?: string
  status?: CourseStatus
  mine?: boolean
}

export const courseApi = {
  list: (params: CourseQuery = {}) => http.get<Course[]>('/courses', { params }),
  detail: (id: number) => http.get<Course>(`/courses/${id}`),
  create: (payload: CourseCreatePayload) => http.post<Course>('/courses', payload),
  update: (id: number, payload: Partial<CourseCreatePayload> & { status?: 'draft' | 'pending' }) =>
    http.patch<Course>(`/courses/${id}`, payload),
  archive: (id: number) => http.delete(`/courses/${id}`),
  students: (id: number) => http.get<CourseStudent[]>(`/courses/${id}/students`),
}

export const enrollApi = {
  my: (semester?: string) => http.get<EnrollmentItem[]>('/enrollments/my', { params: { semester } }),
  enroll: (courseId: number) => http.post<{ enrollment_id: number; remaining: number }>(
    '/enrollments',
    null,
    { params: { course_id: courseId } },
  ),
  drop: (enrollmentId: number) => http.delete(`/enrollments/${enrollmentId}`),
}

export const adminApi = {
  pendingAudits: () => http.get<AuditItem[]>('/admin/course-audits'),
  audit: (courseId: number, action: 'approve' | 'reject', remark?: string) =>
    http.post<Course>(`/admin/course-audits/${courseId}`, { action, remark }),
}