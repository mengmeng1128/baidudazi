import http from './http'

/** AI 助教 */
export interface SourceItem {
  doc_id: number
  doc_title: string
  doc_type: string
  chunk_id: number
  snippet: string
}

export interface AskResult {
  session_id: number
  message_id: number
  answer: string
  degraded: boolean
  intent: string
  sources: SourceItem[]
  tips: string[]
}

export interface SessionItem {
  id: number
  title: string
  scene: string
  updated_at: string
  message_count: number
}

export interface MessageItem {
  id: number
  role: string
  content: string
  degraded: boolean
  sources: SourceItem[]
  created_at: string
}

export interface SessionDetail {
  id: number
  title: string
  scene: string
  messages: MessageItem[]
}

export const assistantApi = {
  ask: (payload: { question: string; session_id?: number | null }) =>
    http.post<AskResult>('/assistant/messages', payload),
  sessions: () => http.get<SessionItem[]>('/assistant/sessions'),
  detail: (id: number) => http.get<SessionDetail>(`/assistant/sessions/${id}`),
}

/** 专注萌宠 */
export interface OutfitItem {
  id: string
  name: string
  exp_required: number
  unlocked: boolean
  wearing: boolean
}

export interface AccessoryItem {
  slot: string
  slot_name: string
  id: string
  name: string
  exp_required: number
  unlocked: boolean
  wearing: boolean
}

export interface PetState {
  nickname: string
  exp: number
  stage: string
  stage_name: string
  species: string
  species_name: string
  outfit: string
  outfit_name: string
  next_stage: string | null
  next_threshold: number | null
  to_next: number | null
  outfits: OutfitItem[]
  accessories: Record<string, string>
  accessory_items: AccessoryItem[]
}

export interface TodayStat {
  stat_date: string
  effective_seconds: number
  session_count: number
  points_earned: number
  cap_applied: boolean
  is_checked_in: boolean
  streak_days: number
  daily_cap_seconds: number
}

export interface FocusStartResult {
  session_id: number
  planned_minutes: number
  started_at: string
  server_now: string
  ends_at: string
  today_effective_seconds: number
  daily_cap_seconds: number
  remaining_cap_seconds: number
}

export interface HeartbeatResult {
  session_id: number
  status: string
  server_now: string
  elapsed_seconds: number
  remaining_seconds: number
  leave_count: number
}

export interface LeaveResult {
  session_id: number
  leave_count: number
  away_seconds: number
}

export interface FocusFinishResult {
  session_id: number
  status: string
  planned_seconds: number
  elapsed_seconds: number
  away_seconds: number
  leave_count: number
  penalty_ratio: number
  effective_seconds: number
  earned_points: number
  capped: boolean
  counted: boolean
  reason: string | null
  streak_days: number
  checked_in: boolean
  pet: PetState
  summary: string
}

export interface FocusStatus {
  today: TodayStat
  pet: PetState
  running: FocusStartResult | null
}

export const focusApi = {
  start: (plannedMinutes: number) => http.post<FocusStartResult>('/focus/sessions', { planned_minutes: plannedMinutes }),
  heartbeat: (id: number) => http.post<HeartbeatResult>(`/focus/sessions/${id}/heartbeat`),
  leave: (id: number, awaySeconds: number) =>
    http.post<LeaveResult>(`/focus/sessions/${id}/leave`, { away_seconds: awaySeconds }),
  finish: (id: number) => http.post<FocusFinishResult>(`/focus/sessions/${id}/finish`),
  status: () => http.get<FocusStatus>('/focus/status'),
  pet: () => http.get<PetState>('/focus/pet'),
  setSpecies: (species: string) => http.post<PetState>('/focus/pet/species', { species }),
  wearOutfit: (outfitId: string) => http.post<PetState>('/focus/pet/outfit', { outfit_id: outfitId }),
  wearAccessory: (slot: string, item: string) =>
    http.post<PetState>('/focus/pet/accessory', { slot, item }),
}