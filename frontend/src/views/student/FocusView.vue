<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { focusApi, type FocusFinishResult, type FocusStatus } from '@/api/assistant'

const status = ref<FocusStatus | null>(null)
const planned = ref(25)
const plannedOptions = [10, 25, 45, 60]
const runningId = ref<number | null>(null)
const remaining = ref(0)
const leaveCount = ref(0)
const result = ref<FocusFinishResult | null>(null)
const busy = ref(false)
const isFullscreen = ref(false)

let timer: number | null = null
let leftAt: number | null = null
let finishing = false
let tick = 0

const clockText = computed(() => {
  const m = Math.floor(remaining.value / 60)
  const s = remaining.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})
const running = computed(() => runningId.value !== null)
const todayMinutes = computed(() => Math.floor((status.value?.today.effective_seconds ?? 0) / 60))
const capMinutes = computed(() => Math.floor((status.value?.today.daily_cap_seconds ?? 10800) / 60))

/**
 * 剩余时间只认服务端心跳的 remaining_seconds：
 * 云端容器是 UTC，返回的时间串不带时区，浏览器按 UTC+8 解析会直接算成“已过期”，
 * 表现就是刚开始专注就被自动结算。绝不能拿 ends_at 与本地时钟相减。
 */
async function syncRemaining(): Promise<void> {
  if (!runningId.value) return
  try {
    const res = await focusApi.heartbeat(runningId.value)
    leaveCount.value = res.data.leave_count
    remaining.value = Math.max(0, res.data.remaining_seconds)
  } catch {
    /* 心跳失败靠本地递减兜底，不打断专注 */
  }
}

async function load() {
  try {
    const res = await focusApi.status()
    status.value = res.data
    if (res.data.running) {
      runningId.value = res.data.running.session_id
      planned.value = res.data.running.planned_minutes
      remaining.value = res.data.running.planned_minutes * 60
      startTicking()
      void syncRemaining()
    }
  } catch {
    /* 拦截器已提示 */
  }
}

function startTicking() {
  stopTicking()
  tick = 0
  timer = window.setInterval(() => {
    if (remaining.value > 0) remaining.value -= 1
    tick += 1
    if (runningId.value && tick % 15 === 0) void syncRemaining()
    if (remaining.value <= 0 && runningId.value && !finishing) void finishFocus(true)
  }, 1000)
}

function stopTicking() {
  if (timer !== null) {
    window.clearInterval(timer)
    timer = null
  }
}

async function enterFullscreen() {
  try {
    if (document.documentElement.requestFullscreen && !document.fullscreenElement) {
      await document.documentElement.requestFullscreen()
    }
  } catch {
    ElMessage.info('当前浏览器不允许自动全屏，专注计时不受影响')
  }
}

async function startFocus() {
  if (busy.value) return
  busy.value = true
  try {
    const res = await focusApi.start(planned.value)
    runningId.value = res.data.session_id
    remaining.value = res.data.planned_minutes * 60
    leaveCount.value = 0
    result.value = null
    leftAt = null
    startTicking()
    await enterFullscreen()
    ElMessage.success('专注开始：离开页面或切走窗口会被记录为分心')
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

function reportLeave() {
  if (!runningId.value || leftAt !== null) return
  leftAt = Date.now()
}

async function reportReturn() {
  if (!runningId.value || leftAt === null) return
  const away = Math.max(1, Math.round((Date.now() - leftAt) / 1000))
  leftAt = null
  try {
    const res = await focusApi.leave(runningId.value, Math.min(away, 3600))
    leaveCount.value = res.data.leave_count
  } catch {
    /* 上报失败不打断专注 */
  }
}

async function finishFocus(auto = false) {
  if (!runningId.value || finishing) return
  finishing = true
  try {
    const res = await focusApi.finish(runningId.value)
    result.value = res.data
    runningId.value = null
    stopTicking()
    if (document.fullscreenElement) {
      await document.exitFullscreen().catch(() => undefined)
    }
    ElMessage({ message: auto ? '专注时长到，已自动结算' : '已结算', type: 'success' })
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    finishing = false
  }
}

function onVisibility() {
  if (document.hidden) reportLeave()
  else void reportReturn()
}

function onBlurEvent() {
  reportLeave()
}

function onFocusEvent() {
  void reportReturn()
}

function onFullscreenChange() {
  isFullscreen.value = Boolean(document.fullscreenElement)
}

onMounted(() => {
  void load()
  document.addEventListener('visibilitychange', onVisibility)
  window.addEventListener('blur', onBlurEvent)
  window.addEventListener('focus', onFocusEvent)
  document.addEventListener('fullscreenchange', onFullscreenChange)
})

onBeforeUnmount(() => {
  stopTicking()
  document.removeEventListener('visibilitychange', onVisibility)
  window.removeEventListener('blur', onBlurEvent)
  window.removeEventListener('focus', onFocusEvent)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
})
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 20px">专注萌宠</h2>
      <p class="jw-muted" style="margin: 0">
        计时以服务端时间为准，前端只做展示；离开次数会记入结算。成长值 = 有效专注分钟数。
      </p>
    </el-card>

    <el-row :gutter="12" style="margin-bottom: 12px">
      <el-col :xs="8" :sm="8">
        <el-card shadow="never"><el-statistic title="今日专注（分钟）" :value="todayMinutes" /></el-card>
      </el-col>
      <el-col :xs="8" :sm="8">
        <el-card shadow="never"><el-statistic title="今日成长值" :value="status?.today.points_earned ?? 0" /></el-card>
      </el-col>
      <el-col :xs="8" :sm="8">
        <el-card shadow="never"><el-statistic title="连续打卡（天）" :value="status?.today.streak_days ?? 0" /></el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span>{{ running ? '专注进行中' : '开始一次专注' }}</span>
          <el-tag v-if="isFullscreen" size="small" type="success">全屏专注</el-tag>
        </div>
      </template>

      <div v-if="!running">
        <div class="chips">
          <el-button
            v-for="m in plannedOptions"
            :key="m"
            :type="planned === m ? 'primary' : 'default'"
            round
            @click="planned = m"
          >
            {{ m }} 分钟
          </el-button>
        </div>
        <div class="custom-row">
          <span class="jw-muted">自定义时长</span>
          <el-input-number v-model="planned" :min="5" :max="180" :step="5" size="default" />
          <span class="jw-muted">分钟（5~180，可自己调）</span>
        </div>
        <el-button type="primary" size="large" :loading="busy" style="margin-top: 12px" @click="startFocus">
          开始专注
        </el-button>
        <p class="jw-muted" style="margin: 8px 0 0; font-size: 13px">
          每日计分上限 {{ capMinutes }} 分钟；单次不足 60 秒不计分；单日最多 8 次计分。
        </p>
      </div>

      <div v-else class="running">
        <div class="clock">{{ clockText }}</div>
        <div class="running__meta">
          <el-tag size="small" effect="plain">离开 {{ leaveCount }} 次</el-tag>
          <el-tag size="small" effect="plain" type="info">已设 {{ planned }} 分钟</el-tag>
        </div>
        <el-button type="danger" plain size="large" style="margin-top: 8px" @click="finishFocus(false)">
          结束并结算
        </el-button>
      </div>
    </el-card>

    <el-card v-if="result" shadow="never" style="margin-bottom: 12px">
      <template #header>本次专注小结</template>
      <p style="margin: 0 0 8px; line-height: 1.7">{{ result.summary }}</p>
      <div class="result__grid">
        <el-tag size="small" :type="result.counted ? 'success' : 'info'">
          有效 {{ Math.floor(result.effective_seconds / 60) }} 分钟
        </el-tag>
        <el-tag size="small" :type="result.counted ? 'success' : 'info'">{{ result.earned_points }} 成长值</el-tag>
        <el-tag size="small" effect="plain">离开 {{ result.leave_count }} 次</el-tag>
        <el-tag v-if="result.capped" size="small" type="warning">触发每日封顶</el-tag>
        <el-tag v-if="!result.counted" size="small" type="info">
          {{ result.reason === 'TOO_SHORT' ? '不足 60 秒未计分' : result.reason === 'SESSION_LIMIT' ? '今日次数已满' : '已结算过' }}
        </el-tag>
      </div>
      <div style="margin-top: 10px">
        <el-progress
          :percentage="result.pet.next_threshold ? Math.min(100, Math.round((result.pet.exp / result.pet.next_threshold) * 100)) : 100"
          :status="result.pet.next_threshold ? undefined : 'success'"
        />
        <p class="jw-muted" style="margin: 6px 0 0; font-size: 13px">
          {{ result.pet.nickname }} · {{ result.pet.stage_name }} · {{ result.pet.exp }} 点{{ result.pet.to_next !== null ? `（距下一阶段还差 ${result.pet.to_next} 点）` : '（已完全体）' }}
        </p>
      </div>
    </el-card>

    <el-card shadow="never">
      <template #header>我的萌宠</template>
      <div class="pet-row">
        <svg class="pet" viewBox="0 0 120 120" aria-hidden="true">
          <ellipse cx="60" cy="104" rx="32" ry="7" fill="#ece2d6" />
          <circle cx="60" cy="66" r="30" fill="#fdf1e7" stroke="#c96a3d" stroke-width="3" />
          <circle cx="50" cy="62" r="3.4" fill="#3b2f2a" />
          <circle cx="70" cy="62" r="3.4" fill="#3b2f2a" />
          <path d="M52 74 Q60 80 68 74" stroke="#c96a3d" stroke-width="2.5" fill="none" stroke-linecap="round" />
          <circle cx="60" cy="24" r="5" fill="#e08a5b" />
          <rect x="57.5" y="29" width="5" height="10" rx="2.5" fill="#c96a3d" />
        </svg>
        <div class="pet-row__text">
          <strong style="font-size: 16px">{{ status?.pet.nickname ?? '小专注' }}</strong>
          <p class="jw-muted" style="margin: 4px 0 8px">
            {{ status?.pet.stage_name }} · 累计 {{ status?.pet.exp ?? 0 }} 点
            {{ status?.pet.next_threshold ? `· 下一阶段 ${status?.pet.next_threshold} 点` : '· 已完全体' }}
          </p>
          <el-progress
            :percentage="status?.pet.next_threshold ? Math.min(100, Math.round(((status?.pet.exp ?? 0) / status.pet.next_threshold) * 100)) : 100"
            :status="status?.pet.next_threshold ? undefined : 'success'"
          />
          <p class="jw-muted" style="margin: 8px 0 0; font-size: 12px">
            阶段：蛋 0 · 幼崽 101 · 少年 301 · 成年 701
          </p>
        </div>
      </div>
      <el-divider />
      <el-descriptions :column="2" size="small" border>
        <el-descriptions-item label="今日打卡">
          {{ status?.today.is_checked_in ? '已打卡' : '还没打卡' }}
        </el-descriptions-item>
        <el-descriptions-item label="今日计分次数">
          {{ status?.today.session_count ?? 0 }} / 8
        </el-descriptions-item>
        <el-descriptions-item label="今日有效时长">
          {{ todayMinutes }} / {{ capMinutes }} 分钟
        </el-descriptions-item>
        <el-descriptions-item label="封顶状态">
          {{ status?.today.cap_applied ? '已封顶' : '正常' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<style scoped>
.chips {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.custom-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 12px;
}

.running {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0 4px;
}

.clock {
  font-size: 52px;
  font-weight: 700;
  letter-spacing: 2px;
  color: var(--jw-primary);
  font-variant-numeric: tabular-nums;
}

.running__meta {
  display: flex;
  gap: 8px;
  margin-top: 4px;
}

.result__grid {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.pet-row {
  display: flex;
  gap: 16px;
  align-items: center;
}

.pet {
  width: 92px;
  height: 92px;
  flex: 0 0 92px;
}

.pet-row__text {
  flex: 1;
  min-width: 0;
}
</style>