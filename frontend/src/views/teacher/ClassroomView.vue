<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import { courseApi, type Course } from '@/api/course'
import {
  classroomApi,
  type Checkin,
  type Discussion,
  type Question,
  type Rollcall,
  type RollcallCandidate,
} from '@/api/classroom'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.id)

const course = ref<Course | null>(null)
const checkins = ref<Checkin[]>([])
const rollcalls = ref<Rollcall[]>([])
const questions = ref<Question[]>([])
const discussions = ref<Discussion[]>([])
const picked = ref<RollcallCandidate | null>(null)
const loading = ref(false)
const busy = ref(false)
const minutes = ref(10)
const discussText = ref('')
const answerDraft = reactive<Record<number, string>>({})

const openCheckin = computed(() => checkins.value.find((c) => c.is_open) ?? null)
const pendingQuestions = computed(() => questions.value.filter((q) => q.status !== 'answered'))

async function load() {
  loading.value = true
  try {
    const [detail, ck, rc, qs, ds] = await Promise.all([
      courseApi.detail(courseId),
      classroomApi.checkins(courseId),
      classroomApi.rollcalls(courseId),
      classroomApi.questions(courseId),
      classroomApi.discussions(courseId),
    ])
    course.value = detail.data
    checkins.value = ck.data
    rollcalls.value = rc.data
    questions.value = qs.data
    discussions.value = ds.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function startCheckin() {
  busy.value = true
  try {
    const res = await classroomApi.createCheckin(courseId, { title: '课堂签到', minutes: minutes.value })
    ElMessage.success(`已发起签到，签到码 ${res.data.code}（${minutes.value} 分钟内有效）`)
    checkins.value = (await classroomApi.checkins(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function roll() {
  busy.value = true
  try {
    const res = await classroomApi.randomRollcall(courseId)
    picked.value = res.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function saveRoll(result: string) {
  if (!picked.value) return
  busy.value = true
  try {
    await classroomApi.recordRollcall(courseId, { student_id: picked.value.student_id, result })
    const label = { present: '到课', absent: '缺勤', late: '迟到' }[result] ?? result
    ElMessage.success(`已记录：${picked.value.name} ${label}`)
    picked.value = null
    rollcalls.value = (await classroomApi.rollcalls(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function answer(q: Question) {
  const text = (answerDraft[q.id] ?? '').trim()
  if (!text) {
    ElMessage.warning('先写回答内容')
    return
  }
  busy.value = true
  try {
    await classroomApi.answer(q.id, text)
    answerDraft[q.id] = ''
    ElMessage.success('已回答，学生端能看到了')
    questions.value = (await classroomApi.questions(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function discuss() {
  const text = discussText.value.trim()
  if (!text) return
  busy.value = true
  try {
    await classroomApi.discuss(courseId, text)
    discussText.value = ''
    discussions.value = (await classroomApi.discussions(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

function resultLabel(result: string): string {
  return { present: '到课', absent: '缺勤', late: '迟到' }[result] ?? result
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <TeacherPageHead
      :title="course ? `${course.name} · 班级空间` : '班级空间'"
      desc="签到、点名、提问、讨论都在这里；学生端「班级」看到的是同一份数据。"
      :back="`/teacher/courses/${courseId}`"
    />

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        课堂签到
        <el-tag v-if="openCheckin" type="success" size="small" effect="plain" style="margin-left: 8px">
          进行中 · 已签 {{ openCheckin.checked }}/{{ openCheckin.total }}
        </el-tag>
      </template>
      <div class="row">
        <div class="row__left">
          <el-input-number v-model="minutes" :min="1" :max="60" size="small" />
          <span class="jw-muted" style="font-size: 12px">分钟有效</span>
          <el-button type="primary" size="small" :loading="busy" @click="startCheckin">发起签到</el-button>
        </div>
        <div v-if="openCheckin" class="code">
          <span class="jw-muted" style="font-size: 12px">把码报给全班</span>
          <strong class="code__num">{{ openCheckin.code }}</strong>
          <span class="jw-muted" style="font-size: 12px">截止 {{ openCheckin.closes_at }}</span>
        </div>
      </div>
      <el-divider content-position="left">签到历史</el-divider>
      <p v-for="c in checkins" :key="c.id" class="line">
        <span>{{ c.title }} · {{ c.opened_at }}</span>
        <el-progress :percentage="c.total ? Math.round((c.checked / c.total) * 100) : 0" :stroke-width="10" style="width: 160px" />
        <span class="jw-muted">{{ c.checked }}/{{ c.total }}</span>
      </p>
      <el-empty v-if="checkins.length === 0" description="还没发起过签到" :image-size="64" />
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>随机点名</template>
      <div class="row">
        <el-button type="primary" :loading="busy" @click="roll">随机抽一位同学</el-button>
        <div v-if="picked" class="picked">
          <strong>{{ picked.name }}</strong>
          <span class="jw-muted">{{ picked.student_no }} · {{ picked.class_name }}</span>
          <div class="picked__actions">
            <el-button size="small" type="success" @click="saveRoll('present')">到课</el-button>
            <el-button size="small" type="warning" @click="saveRoll('late')">迟到</el-button>
            <el-button size="small" type="danger" @click="saveRoll('absent')">缺勤</el-button>
          </div>
        </div>
      </div>
      <el-divider content-position="left">点名记录</el-divider>
      <p v-for="r in rollcalls" :key="r.id" class="line">
        <span>{{ r.name }}（{{ r.student_no }}）</span>
        <el-tag size="small" :type="r.result === 'present' ? 'success' : r.result === 'late' ? 'warning' : 'danger'" effect="plain">
          {{ resultLabel(r.result) }}
        </el-tag>
        <span class="jw-muted">{{ r.created_at }}</span>
      </p>
      <el-empty v-if="rollcalls.length === 0" description="还没点过名" :image-size="64" />
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        课堂提问
        <span class="jw-muted" style="font-weight: 400; font-size: 13px">
          （共 {{ questions.length }} 条，待回答 {{ pendingQuestions.length }} 条）
        </span>
      </template>
      <div v-for="q in questions" :key="q.id" class="item">
        <div class="item__head">
          <el-tag size="small" :type="q.status === 'answered' ? 'success' : 'warning'" effect="plain">
            {{ q.status === 'answered' ? '已回答' : '待回答' }}
          </el-tag>
          <span class="jw-muted" style="font-size: 12px">{{ q.student_name }}（{{ q.student_no }}）· {{ q.created_at }}</span>
        </div>
        <p class="item__body">{{ q.content }}</p>
        <div v-if="q.answer" class="item__answer">
          <strong>我的回答：</strong>{{ q.answer }}
        </div>
        <div v-else class="composer">
          <el-input v-model="answerDraft[q.id]" maxlength="2000" placeholder="写回答，学生端会看到" @keyup.enter="answer(q)" />
          <el-button size="small" type="primary" :loading="busy" @click="answer(q)">回答</el-button>
        </div>
      </div>
      <el-empty v-if="questions.length === 0" description="还没有学生提问" :image-size="64" />
    </el-card>

    <el-card shadow="never">
      <template #header>班级讨论（{{ discussions.length }} 条）</template>
      <div class="composer">
        <el-input v-model="discussText" maxlength="1000" placeholder="发一条通知或引导讨论" @keyup.enter="discuss" />
        <el-button type="primary" :loading="busy" @click="discuss">发送</el-button>
      </div>
      <div v-for="d in discussions" :key="d.id" class="item">
        <div class="item__head">
          <el-tag size="small" :type="d.role === 'teacher' ? 'success' : 'info'" effect="plain">
            {{ d.role === 'teacher' ? '老师' : '同学' }}
          </el-tag>
          <span class="jw-muted" style="font-size: 12px">{{ d.author_name }} · {{ d.created_at }}</span>
        </div>
        <p class="item__body">{{ d.content }}</p>
      </div>
      <el-empty v-if="discussions.length === 0" description="还没有讨论" :image-size="64" />
    </el-card>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

.row__left {
  display: flex;
  gap: 8px;
  align-items: center;
}

.code {
  display: flex;
  gap: 10px;
  align-items: baseline;
}

.code__num {
  font-size: 26px;
  letter-spacing: 6px;
  color: #c96a3d;
}

.line {
  display: flex;
  gap: 12px;
  align-items: center;
  margin: 8px 0;
  font-size: 13px;
  flex-wrap: wrap;
}

.picked {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
  padding: 8px 12px;
  background: #fff8f1;
  border-radius: 8px;
}

.picked__actions {
  display: flex;
  gap: 6px;
}

.item {
  padding: 10px 0;
  border-bottom: 1px dashed var(--jw-border);
}

.item:last-child {
  border-bottom: none;
}

.item__head {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.item__body {
  margin: 6px 0 0;
  font-size: 14px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.item__answer {
  margin-top: 8px;
  padding: 8px 10px;
  background: #f4f8f2;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.7;
}

.composer {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

@media (max-width: 480px) {
  .composer {
    flex-direction: column;
  }
}
</style>