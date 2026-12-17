import http from './http'

export interface VideoItem {
  id: number
  course_id: number
  course_name: string
  title: string
  url: string
  size_bytes: number
  size_mb: number
  content_type: string
  created_at: string
  author_name: string
}

export const videoApi = {
  list: (courseId: number) => http.get<VideoItem[]>(`/courses/${courseId}/videos`),
  create: (
    courseId: number,
    payload: { title: string; url: string; size_bytes?: number; content_type?: string },
  ) => http.post<VideoItem>(`/courses/${courseId}/videos`, payload),
}