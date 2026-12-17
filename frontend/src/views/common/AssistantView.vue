<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { assistantApi, type SourceItem } from '@/api/assistant'
import {
  PREVIEW_TEXT,
  RATE_MAX,
  RATE_MIN,
  VOICE_PRESETS,
  clampRate,
  finalRate,
  loadVoicePref,
  presetById,
  saveVoicePref,
  speakWith,
  stopSpeaking,
  zhVoiceCount,
} from '@/utils/voice'

interface Bubble {
  role: 'user' | 'assistant'
  content: string
  degraded?: boolean
  sources?: SourceItem[]
  intent?: string
  tips?: string[]
}

const messages = ref<Bubble[]>([])
const question = ref('')
const sessionId = ref<number | null>(null)
const sending = ref(false)
const ttsOn = ref(false)
const listEl = ref<HTMLElement | null>(null)

const savedPref = loadVoicePref()
const voicePreset = ref(savedPref.preset)
const rateMultiplier = ref(savedPref.rate)
const voiceCount = ref(0)
const previewing = ref(false)
const currentPreset = computed(() => presetById(voicePreset.value))

const quickQuestions = ['怎么选课？', '作业截止后还能提交吗？', '链表反转怎么写？', '时间复杂度怎么估？']

onMounted(() => {
  messages.value = [
    {
      role: 'assistant',
      content: '你好，我是知衡助教。选课、作业、成绩、系统操作都可以问我；作业题我只给思路，不给答案。',
    },
  ]
  // 系统音色列表首帧可能为空，需要听 voiceschanged
  const readVoices = () => {
    voiceCount.value = zhVoiceCount()
  }
  readVoices()
  if ('speechSynthesis' in window) {
    window.speechSynthesis.addEventListener?.('voiceschanged', readVoices)
  }
})

// 声线与语速存本地，刷新后保持
watch([voicePreset, rateMultiplier], ([preset, rate]) => {
  saveVoicePref({ preset, rate })
})

function scrollBottom() {
  nextTick(() => {
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
  })
}

function speak(text: string) {
  if (!ttsOn.value) return
  speakWith(text, voicePreset.value, rateMultiplier.value).catch(() => {
    /* 设备不支持语音合成时静默降级，不影响文字回答 */
  })
}

async function previewVoice() {
  if (!('speechSynthesis' in window)) {
    ElMessage.warning('当前浏览器不支持语音合成，建议换用 Chrome / Edge')
    return
  }
  previewing.value = true
  try {
    await speakWith(PREVIEW_TEXT, voicePreset.value, rateMultiplier.value)
  } finally {
    previewing.value = false
  }
}

function stopVoice() {
  stopSpeaking()
  previewing.value = false
}

function handleRate(value: number | number[]) {
  rateMultiplier.value = clampRate(Number(Array.isArray(value) ? value[0] : value))
}

async function send(text?: string) {
  const q = (text ?? question.value).trim()
  if (!q || sending.value) return
  question.value = ''
  messages.value.push({ role: 'user', content: q })
  scrollBottom()
  sending.value = true
  try {
    const res = await assistantApi.ask({ question: q, session_id: sessionId.value })
    const data = res.data
    sessionId.value = data.session_id
    messages.value.push({
      role: 'assistant',
      content: data.answer,
      degraded: data.degraded,
      sources: data.sources,
      intent: data.intent,
      tips: data.tips,
    })
    speak(data.answer)
  } catch {
    /* 拦截器已提示 */
  } finally {
    sending.value = false
    scrollBottom()
  }
}
</script>

<template>
  <div class="jw-page assistant">
    <el-card shadow="never" class="assistant__head">
      <div class="head__row">
        <svg class="avatar" viewBox="0 0 80 80" aria-hidden="true">
          <rect x="38" y="4" width="4" height="12" rx="2" fill="#c96a3d" />
          <circle cx="40" cy="4" r="3.5" fill="#e08a5b" />
          <circle cx="40" cy="36" r="22" fill="#fdf1e7" stroke="#c96a3d" stroke-width="2" />
          <circle class="eye" cx="32" cy="33" r="3.4" fill="#3b2f2a" />
          <circle class="eye" cx="48" cy="33" r="3.4" fill="#3b2f2a" />
          <path d="M31 42 Q40 49 49 42" stroke="#c96a3d" stroke-width="2.2" fill="none" stroke-linecap="round" />
          <rect x="17" y="56" width="46" height="18" rx="9" fill="#f3ede4" stroke="#c96a3d" stroke-width="2" />
        </svg>
        <div class="head__text">
          <h2 style="margin: 0">知衡助教</h2>
          <p class="jw-muted" style="margin: 4px 0 0">
            7×24 在线 · 只依据课程 FAQ 与操作指南回答 · 作业题给思路不给答案
          </p>
        </div>
        <el-switch v-model="ttsOn" active-text="语音" inline-prompt />
      </div>

      <div class="head__config">
        <span class="head__label">声线</span>
        <el-select v-model="voicePreset" size="small" style="width: 108px">
          <el-option v-for="p in VOICE_PRESETS" :key="p.id" :label="p.name" :value="p.id" />
        </el-select>
        <span class="head__label">语速</span>
        <el-slider
          :model-value="rateMultiplier"
          :min="RATE_MIN"
          :max="RATE_MAX"
          :step="0.05"
          size="small"
          style="flex: 1; min-width: 88px"
          :format-tooltip="(v: number) => `${v.toFixed(2)}×`"
          @update:model-value="handleRate"
        />
        <el-button size="small" :loading="previewing" @click="previewVoice">试听</el-button>
        <el-button v-if="previewing" size="small" text @click="stopVoice">停止</el-button>
      </div>
      <p class="head__note">
        当前：{{ currentPreset.name }}（{{ currentPreset.hint }}）· 实际语速
        {{ finalRate(currentPreset, rateMultiplier).toFixed(2) }}× · 本机中文音色 {{ voiceCount }} 个
        <span v-if="!voiceCount">（未检测到中文音色，将使用系统默认音色）</span>
        <br />
        语音只朗读助教回答，需打开右上角「语音」开关；声音由浏览器合成，不用联网。
      </p>
    </el-card>

    <div ref="listEl" class="chat">
      <div v-for="(msg, i) in messages" :key="i" class="bubble-row" :class="`bubble-row--${msg.role}`">
        <div class="bubble" :class="`bubble--${msg.role}`">
          <div class="bubble__text">{{ msg.content }}</div>
          <div v-if="msg.degraded" class="bubble__flag">演示应答（未配置模型密钥，内容来自课程资料原文）</div>
          <div v-if="msg.sources && msg.sources.length" class="bubble__sources">
            <el-tag v-for="s in msg.sources" :key="s.chunk_id" size="small" effect="plain" style="margin: 4px 6px 0 0">
              {{ s.doc_title }}
            </el-tag>
            <div class="jw-muted" style="margin-top: 6px; font-size: 12px">
              {{ msg.sources[0].snippet }}
            </div>
          </div>
          <ul v-if="msg.tips && msg.tips.length" class="bubble__tips">
            <li v-for="tip in msg.tips" :key="tip">{{ tip }}</li>
          </ul>
        </div>
      </div>
      <div v-if="sending" class="bubble-row bubble-row--assistant">
        <div class="bubble bubble--assistant">思考中…</div>
      </div>
    </div>

    <div class="quick">
      <el-button v-for="q in quickQuestions" :key="q" size="small" round @click="send(q)">{{ q }}</el-button>
    </div>

    <div class="composer">
      <el-input
        v-model="question"
        placeholder="输入你的问题，例如：选课入口在哪？"
        maxlength="500"
        show-word-limit
        @keyup.enter="send()"
      />
      <el-button type="primary" :loading="sending" @click="send()">发送</el-button>
    </div>
  </div>
</template>

<style scoped>
.assistant {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 56px - var(--jw-tabbar-height, 0px) - 32px);
  padding-bottom: 8px;
}

.assistant__head {
  margin-bottom: 12px;
}

.head__row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.head__text {
  flex: 1;
  min-width: 0;
}

.head__config {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  flex-wrap: wrap;
}

.head__label {
  font-size: 13px;
  color: var(--jw-muted);
}

.head__note {
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--jw-muted);
}

.avatar {
  width: 56px;
  height: 56px;
  flex: 0 0 56px;
  animation: float 3.2s ease-in-out infinite;
}

.eye {
  animation: blink 4.5s infinite;
  transform-origin: center;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-4px); }
}

@keyframes blink {
  0%, 92%, 100% { transform: scaleY(1); }
  95% { transform: scaleY(0.1); }
}

.chat {
  flex: 1;
  overflow-y: auto;
  padding: 4px 2px 12px;
}

.bubble-row {
  display: flex;
  margin-bottom: 10px;
}

.bubble-row--user {
  justify-content: flex-end;
}

.bubble {
  max-width: 82%;
  padding: 10px 12px;
  border-radius: 12px;
  line-height: 1.6;
  font-size: 14px;
  white-space: pre-wrap;
  word-break: break-word;
}

.bubble--assistant {
  background: var(--jw-surface);
  border: 1px solid var(--jw-border);
  border-top-left-radius: 4px;
}

.bubble--user {
  background: #f6e7dd;
  border-top-right-radius: 4px;
}

.bubble__flag {
  margin-top: 6px;
  font-size: 12px;
  color: #b07a3a;
}

.bubble__sources {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--jw-border);
}

.bubble__tips {
  margin: 8px 0 0;
  padding-left: 18px;
  font-size: 13px;
  color: var(--jw-muted);
}

.quick {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding: 4px 0 8px;
  flex-wrap: wrap;
}

.composer {
  display: flex;
  gap: 8px;
  padding-top: 4px;
}

@media (max-width: 767px) {
  .assistant {
    height: calc(100vh - 56px - 56px - 24px);
  }
}
</style>