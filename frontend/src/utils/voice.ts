/**
 * 助教声线：只用浏览器语音合成（speechSynthesis），靠 pitch / rate / 系统音色选择模拟不同声线。
 *
 * 设计口径：
 * - 每种声线有固定的基础语速（preset.rate）与音调（preset.pitch）；
 * - 用户可再乘一个语速倍率（0.6~1.6），最终 rate = clamp(preset.rate × 倍率)；
 * - 系统音色按性别关键字优先挑中文音色；没有对应音色就退回任意中文音色（仍可用，只是音色差异变小）；
 * - 偏好存 localStorage，刷新后保持。
 */

export interface VoicePreset {
  id: string
  name: string
  hint: string
  pitch: number
  rate: number
  prefer: 'female' | 'male' | 'any'
}

export const VOICE_PRESETS: VoicePreset[] = [
  { id: 'sweet', name: '甜美', hint: '音调偏高、轻快', pitch: 1.45, rate: 1.08, prefer: 'female' },
  { id: 'gentle', name: '温柔', hint: '音调略高、语速放缓', pitch: 1.12, rate: 0.92, prefer: 'female' },
  { id: 'youth', name: '青年', hint: '自然中音（默认）', pitch: 1.0, rate: 1.02, prefer: 'any' },
  { id: 'uncle', name: '大叔', hint: '低沉稳重', pitch: 0.68, rate: 0.95, prefer: 'male' },
  { id: 'robot', name: '机器人', hint: '低音匀速，像播报', pitch: 0.55, rate: 0.88, prefer: 'any' },
  { id: 'funny', name: '搞怪', hint: '高音调 + 快语速', pitch: 1.7, rate: 1.3, prefer: 'any' },
]

export const RATE_MIN = 0.6
export const RATE_MAX = 1.6
export const DEFAULT_PRESET = 'gentle'
const STORAGE_KEY = 'jw_assistant_voice'

export interface VoicePref {
  preset: string
  rate: number
}

const FEMALE_HINTS = ['huihui', 'xiaoxiao', 'xiaoyi', 'yaoyao', 'female', 'lili', '女']
const MALE_HINTS = ['kangkang', 'yunxi', 'yunjian', 'yunyang', 'male', '男']

export function presetById(id: string): VoicePreset {
  return VOICE_PRESETS.find((p) => p.id === id) ?? VOICE_PRESETS[2]
}

export function clampRate(value: number): number {
  if (!Number.isFinite(value)) return 1
  return Math.min(RATE_MAX, Math.max(RATE_MIN, Number(value.toFixed(2))))
}

export function loadVoicePref(): VoicePref {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<VoicePref>
      if (typeof parsed.preset === 'string' && typeof parsed.rate === 'number') {
        return { preset: presetById(parsed.preset).id, rate: clampRate(parsed.rate) }
      }
    }
  } catch {
    /* 存了坏数据就用默认，不影响使用 */
  }
  return { preset: DEFAULT_PRESET, rate: 1 }
}

export function saveVoicePref(pref: VoicePref): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ preset: pref.preset, rate: clampRate(pref.rate) }))
  } catch {
    /* 隐私模式写入失败可忽略 */
  }
}

function isChinese(v: SpeechSynthesisVoice): boolean {
  return /zh|cmn|chinese/i.test(`${v.lang} ${v.name}`)
}

export function zhVoices(): SpeechSynthesisVoice[] {
  if (!('speechSynthesis' in window)) return []
  return window.speechSynthesis.getVoices().filter(isChinese)
}

export function zhVoiceCount(): number {
  return zhVoices().length
}

/** 按声线偏好挑一个中文音色；没有对应性别就退回第一个中文音色，没有中文音色返回 null */
export function pickChineseVoice(prefer: 'female' | 'male' | 'any'): SpeechSynthesisVoice | null {
  const list = zhVoices()
  if (!list.length) return null
  if (prefer === 'any') return list[0]
  const hints = prefer === 'female' ? FEMALE_HINTS : MALE_HINTS
  return list.find((v) => hints.some((h) => v.name.toLowerCase().includes(h))) ?? list[0]
}

/** 最终语速：声线基础语速 × 用户倍率，限制在浏览器可用区间 */
export function finalRate(preset: VoicePreset, rateMultiplier: number): number {
  const value = preset.rate * clampRate(rateMultiplier)
  return Math.min(2, Math.max(0.5, Number(value.toFixed(2))))
}

/**
 * 朗读文本。
 * @returns Promise 在 onend / onerror 时都会 resolve —— 语音失败按"降级静音"处理，不打断对话。
 */
export function speakWith(
  text: string,
  presetId: string,
  rateMultiplier: number,
  onStart?: () => void,
): Promise<void> {
  if (!('speechSynthesis' in window)) return Promise.reject(new Error('NO_TTS'))
  const preset = presetById(presetId)
  window.speechSynthesis.cancel()
  return new Promise<void>((resolve) => {
    const utter = new SpeechSynthesisUtterance(text)
    utter.lang = 'zh-CN'
    utter.pitch = preset.pitch
    utter.rate = finalRate(preset, rateMultiplier)
    const voice = pickChineseVoice(preset.prefer)
    if (voice) utter.voice = voice

    let finished = false
    let timer: ReturnType<typeof setTimeout> | null = null
    const finish = () => {
      if (finished) return
      finished = true
      if (timer) clearTimeout(timer)
      resolve()
    }
    utter.onend = finish
    utter.onerror = finish
    // 兜底：部分浏览器/设备不触发 onend（语音被系统静音、长句被截断），
    // 按文本长度估算时长，到点强制 cancel 并释放，避免按钮一直 loading
    const guardMs = Math.min(60_000, Math.max(8_000, text.length * 250))
    timer = setTimeout(() => {
      window.speechSynthesis.cancel()
      finish()
    }, guardMs)

    onStart?.()
    window.speechSynthesis.speak(utter)
  })
}

export function stopSpeaking(): void {
  if ('speechSynthesis' in window) window.speechSynthesis.cancel()
}

/** 试听文案：能听出音调差异，又不会太长 */
export const PREVIEW_TEXT = '我是知衡助教，现在用这个声线陪你学习。专注的每一分钟，都会变成萌宠的成长值。'