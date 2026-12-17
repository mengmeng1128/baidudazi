import http from './http'

export interface ClassMember {
  student_id: number
  student_no: string
  name: string
}

export interface ClassGroup {
  id: number
  name: string
  note: string | null
  member_count: number
  members: ClassMember[]
  created_at: string
}

export interface DistributeResult {
  assignment_id: number
  visible_to_all: boolean
  targets: { class_id: number; name: string; member_count: number }[]
}

/** 班级分组与作业分发（批次3-3） */
export const classGroupApi = {
  list: (courseId: number) => http.get<ClassGroup[]>(`/courses/${courseId}/classes`),
  create: (courseId: number, payload: { name: string; note?: string | null; student_ids: number[] }) =>
    http.post<ClassGroup>(`/courses/${courseId}/classes`, payload),
  distribute: (assignmentId: number, classIds: number[]) =>
    http.post<DistributeResult>(`/assignments/${assignmentId}/distribute`, { class_ids: classIds }),
  targets: (assignmentId: number) => http.get<DistributeResult>(`/assignments/${assignmentId}/targets`),
}