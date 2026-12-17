import http from './http'

export interface AssignmentItem {
  id: number
  course_id: number
  course_name: string
  title: string
  content: string
  deadline: string
  created_at: string
  submitted: boolean
  is_late: boolean
  status: string | null
  score: number | null
  teacher_comment: string | null
  ai_comment: string | null
  images: string[]
  submitted_count: number
  pending_count: number
}

export interface SubmissionItem {
  submission_id: number
  student_id: number
  student_no: string
  name: string
  class_name: string
  content_text: string
  submitted_at: string
  is_late: boolean
  status: string
  score: number | null
  teacher_comment: string | null
  ai_comment: string | null
  ai_status: string
  images: string[]
}

export interface MyGradeItem {
  course_id: number
  code: string
  name: string
  credit: number
  teacher_name: string
  usual: number | null
  exam: number | null
  final: number | null
  is_warning: boolean
}

export interface MyGradeSummary {
  items: MyGradeItem[]
  avg_score: number | null
  total_credit: number
  warning_count: number
}

export interface CourseGradeItem {
  student_id: number
  student_no: string
  name: string
  class_name: string
  usual: number | null
  exam: number | null
  final: number | null
  is_warning: boolean
}

export interface AlertItem {
  course_id: number
  course_name: string
  student_id: number | null
  student_no: string | null
  name: string | null
  final: number
  threshold: number
}

export interface AlertSummary {
  items: AlertItem[]
  threshold: number
  count: number
}

export interface SubmitPayload {
  content_text: string
  image_urls?: string[]
}

export interface ReviewPayload {
  score: number
  teacher_comment?: string | null
  ai_comment?: string | null
}

export const assignmentApi = {
  list: (courseId?: number) => http.get<AssignmentItem[]>('/assignments', { params: { course_id: courseId } }),
  detail: (id: number) => http.get<AssignmentItem>(`/assignments/${id}`),
  create: (payload: { course_id: number; title: string; content: string; deadline: string }) =>
    http.post<AssignmentItem>('/assignments', payload),
  submit: (id: number, payload: SubmitPayload) =>
    http.post<{ submission_id: number; is_late: boolean; status: string; submitted_at: string; images: string[] }>(
      `/assignments/${id}/submissions`,
      payload,
    ),
  submissions: (id: number) => http.get<SubmissionItem[]>(`/assignments/${id}/submissions`),
  review: (submissionId: number, payload: ReviewPayload) =>
    http.post(`/submissions/${submissionId}/review`, payload),
  aiFeedback: (submissionId: number) =>
    http.post<{ ai_comment: string; degraded: boolean; source: string }>(
      `/submissions/${submissionId}/ai-feedback`,
    ),
}

/** 图片上传：先传图拿 /uploads/xxx 地址，再随作业提交 */
export const uploadApi = {
  image: (form: FormData) => http.post<{ url: string; size: number; content_type: string }>('/uploads', form),
}

export const gradeApi = {
  my: () => http.get<MyGradeSummary>('/grades/my'),
  course: (courseId: number) => http.get<CourseGradeItem[]>(`/courses/${courseId}/grades`),
  save: (courseId: number, items: { student_id: number; usual: number | null; exam: number | null }[]) =>
    http.put<{ updated: number; failed: { student_id: number; reason: string }[] }>(
      `/courses/${courseId}/grades`,
      { items },
    ),
  alerts: (courseId?: number) =>
    http.get<AlertSummary>('/grades/alerts', { params: { course_id: courseId } }),
}

/** 学生画像（批次3-2）：教师按课程看到的聚合行 */
export interface StudentProfile {
  student_id: number
  student_no: string
  name: string
  class_name: string | null
  final_score: number | null
  assignment_total: number
  submitted: number
  missing: number
  late: number
  focus_minutes: number
  checkin_total: number
  checkin_done: number
  whispers: number
  is_warning: boolean
}

export const profileApi = {
  byCourse: (courseId: number) => http.get<StudentProfile[]>(`/courses/${courseId}/student-profiles`),
}