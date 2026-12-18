import http from './http'

export interface Whisper {
  id: number
  course_id: number
  course_name: string
  branch: string
  slot: number
  mood: string
  content: string
  status: string
  reject_reason: string
  ai_reply: string
  teacher_reply: string
  teacher_name: string
  created_at: string
  reviewed_at: string
  mine: boolean
  ai_degraded: boolean
  is_resolved: boolean
  star_color: string
  star_pos: string
  resolved_at: string
}

export interface WhisperPayload {
  course_id: number
  content: string
  branch: string
  slot: number
  mood: string
}

export const moodApi = {
  create: (payload: WhisperPayload) => http.post<Whisper>('/mood/whispers', payload),
  resolve: (id: number, payload: { color: string; star_pos?: string }) =>
    http.patch<Whisper>(`/mood/whispers/${id}/resolve`, payload),
  my: () => http.get<Whisper[]>('/mood/whispers/my'),
  byCourse: (courseId: number) => http.get<Whisper[]>(`/courses/${courseId}/mood/whispers`),
  teacherReply: (id: number, reply: string) => http.post<Whisper>(`/mood/whispers/${id}/teacher-reply`, { reply }),
  adminList: (status?: string) =>
    http.get<Whisper[]>('/admin/mood/whispers', { params: status ? { status } : undefined }),
  adminReview: (id: number, payload: { status: string; reject_reason?: string }) =>
    http.post<Whisper>(`/admin/mood/whispers/${id}/review`, payload),
}

export const MOODS = [
  { id: 'calm', label: '平静', emoji: '🌿' },
  { id: 'joy', label: '开心', emoji: '☀️' },
  { id: 'anxious', label: '焦虑', emoji: '🌪️' },
  { id: 'sad', label: '难过', emoji: '🌧️' },
  { id: 'angry', label: '生气', emoji: '🔥' },
]

export const BRANCHES = [
  { id: 'trunk', label: '埋进树干', desc: '最里面的心事' },
  { id: 'branch', label: '挂在树枝', desc: '想被看见' },
  { id: 'leaf', label: '放在叶尖', desc: '轻轻说出来' },
]

/** 树上 8 个挂载点（百分比），按埋藏位置分三组 */
export const SLOT_POS: Record<string, Array<{ x: number; y: number }>> = {
  trunk: [
    { x: 30, y: 72 },
    { x: 66, y: 76 },
    { x: 40, y: 84 },
    { x: 72, y: 86 },
    { x: 26, y: 62 },
    { x: 62, y: 60 },
    { x: 48, y: 70 },
    { x: 34, y: 90 },
  ],
  branch: [
    { x: 30, y: 44 },
    { x: 54, y: 36 },
    { x: 70, y: 46 },
    { x: 42, y: 28 },
    { x: 64, y: 30 },
    { x: 36, y: 52 },
    { x: 58, y: 54 },
    { x: 76, y: 38 },
  ],
  leaf: [
    { x: 24, y: 28 },
    { x: 44, y: 18 },
    { x: 66, y: 22 },
    { x: 82, y: 32 },
    { x: 32, y: 14 },
    { x: 54, y: 8 },
    { x: 72, y: 12 },
    { x: 86, y: 22 },
  ],
}

export function positionOf(branch: string, slot: number): { x: number; y: number } {
  const group = SLOT_POS[branch] ?? SLOT_POS.leaf
  return group[(slot || 0) % group.length]
}