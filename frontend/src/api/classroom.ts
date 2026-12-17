import http from './http'

export interface CheckinRecord {
  student_id: number
  student_no: string
  name: string
  checked_at: string
}

export interface Checkin {
  id: number
  course_id: number
  course_name: string
  title: string
  code: string
  opened_at: string
  closes_at: string
  is_open: boolean
  total: number
  checked: number
  my_checked: boolean
  records: CheckinRecord[]
}

export interface CheckinResult {
  checkin_id: number
  checked: boolean
  checked_at: string
  checked_count: number
}

export interface RollcallCandidate {
  student_id: number
  student_no: string
  name: string
  class_name: string
}

export interface Rollcall {
  id: number
  course_id: number
  student_id: number
  student_no: string
  name: string
  result: string
  created_at: string
}

export interface Question {
  id: number
  course_id: number
  student_id: number
  student_no: string
  student_name: string
  content: string
  status: string
  answer: string
  answered_at: string
  created_at: string
}

export interface Discussion {
  id: number
  course_id: number
  user_id: number
  author_name: string
  role: string
  content: string
  created_at: string
}

export const classroomApi = {
  checkins: (courseId: number) => http.get<Checkin[]>(`/courses/${courseId}/checkins`),
  checkin: (id: number) => http.get<Checkin>(`/checkins/${id}`),
  createCheckin: (courseId: number, payload: { title?: string; minutes?: number }) =>
    http.post<Checkin>(`/courses/${courseId}/checkins`, payload),
  doCheckin: (id: number, code: string) => http.post<CheckinResult>(`/checkins/${id}/checkin`, { code }),
  randomRollcall: (courseId: number) => http.post<RollcallCandidate>(`/courses/${courseId}/rollcalls/random`),
  recordRollcall: (courseId: number, payload: { student_id: number; result: string }) =>
    http.post<Rollcall>(`/courses/${courseId}/rollcalls`, payload),
  rollcalls: (courseId: number) => http.get<Rollcall[]>(`/courses/${courseId}/rollcalls`),
  questions: (courseId: number) => http.get<Question[]>(`/courses/${courseId}/questions`),
  ask: (courseId: number, content: string) => http.post<Question>(`/courses/${courseId}/questions`, { content }),
  answer: (id: number, answer: string) => http.post<Question>(`/questions/${id}/answer`, { answer }),
  discussions: (courseId: number) => http.get<Discussion[]>(`/courses/${courseId}/discussions`),
  discuss: (courseId: number, content: string) =>
    http.post<Discussion>(`/courses/${courseId}/discussions`, { content }),
}