import http from './http'

export interface DrawingItem {
  id: number
  course_id: number
  course_name: string
  student_id: number
  student_no: string
  student_name: string
  title: string
  strokes: string
  review: string
  reviewed_at: string
  created_at: string
  is_reviewed: boolean
}

export interface DrawingAiResult {
  strokes: string
  title: string
  theme: string
  degraded: boolean
}

export const drawingApi = {
  list: (courseId: number) => http.get<DrawingItem[]>(`/courses/${courseId}/drawings`),
  save: (courseId: number, payload: { title: string; strokes: string }) =>
    http.post<DrawingItem>(`/courses/${courseId}/drawings`, payload),
  review: (id: number, review: string) => http.post<DrawingItem>(`/drawings/${id}/review`, { review }),
  aiGenerate: (payload: { prompt: string; course_id: number }) =>
    http.post<DrawingAiResult>('/drawings/ai-generate', payload),
}

export interface RenderedStroke {
  c: string
  w: number
  points: string
}

/** 把后端存的笔画 JSON 转成 SVG polyline 可用的点串（缩略展示用） */
export function renderStrokes(raw: string): RenderedStroke[] {
  try {
    const data = JSON.parse(raw) as Array<{ c?: string; w?: number; p?: number[][] }>
    if (!Array.isArray(data)) return []
    return data
      .filter((s) => Array.isArray(s.p) && s.p.length)
      .map((s) => ({
        c: s.c || '#c96a3d',
        w: s.w || 3,
        points: s.p!.map((pt) => `${pt[0]},${pt[1]}`).join(' '),
      }))
  } catch {
    return []
  }
}