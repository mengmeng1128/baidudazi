<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { enrollApi, type EnrollmentItem } from '@/api/course'
import { classroomApi, type Checkin, type Discussion, type Question } from '@/api/classroom'

const myCourses = ref<EnrollmentItem[]>([])
const courseId = ref<number | null>(null)
const checkins = ref<Checkin[]>([])
const questions = ref<Question[]>([])
const discussions = ref<Discussion[]>([])
const loading = ref(false)
const busy = ref(false)
const code = ref('')
const askText = ref('')
const discussText = ref('')

const openCheckin = computed(() => checkins.value.find((c) => c.is_open) ?? null)
const latestCheckin = computed(() => checkins.value[0] ?? null)
const pendingQuestions = computed(() => questions.value.filter((q) => q.status !== 'answered'))

async function loadCourses() {
  try {
    const res = await enrollApi.my()
    myCourses.value = res.data.filter((c) => c.status === 'selected')
    if (!courseId.value && myCourses.value.length) {
      courseId.value = myCourses.value[0].course_id
      await loadSpace()
    }
  } catch {
    /* 拦截器已提示 */
  }
}

async function loadSpace() {
  if (!courseId.value) return
  loading.value = true
  try {
    const [a, b, c] = await Promise.all([
      classroomApi.checkins(courseId.value),
      classroomApi.questions(courseId.value),
      classroomApi.discussions(courseId.value),
    ])
    checkins.value = a.data
    questions.value = b.data
    discussions.value = c.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function onCourseChange() {
  code.value = ''
  await loadSpace()
}

async function submitCheckin() {
  if (!openCheckin.value) {
    ElMessage.info('现在没有进行中的签到，等老师发起点名再签')
    return
  }
  const value = code.value.trim()
  if (value.length < 4) {
    ElMessage.warning('请输入老师报的 4 位签到码')
    return
  }
  busy.value = true
  try {
    const res = await classroomApi.doCheckin(openCheckin.value.id, value)
    ElMessage.success(`签到成功，全班已签 ${res.data.checked_count} 人`)
    code.value = ''
    await loadSpace()
  } catch {
    /* 拦截器已提示（码错 / 已结束） */
  } finally {
    busy.value = false
  }
}

async function ask() {
  const text = askText.value.trim()
  if (!text || !courseId.value) return
  busy.value = true
  try {
    await classroomApi.ask(courseId.value, text)
    askText.value = ''
    ElMessage.success('已提交，老师会在提问区回答')
    questions.value = (await classroomApi.questions(courseId.value)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function discuss() {
  const text = discussText.value.trim()
  if (!text || !courseId.value) return
  busy.value = true
  try {
    await classroomApi.discuss(courseId.value, text)
    discussText.value = ''
    discussions.value = (await classroomApi.discussions(courseId.value)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

onMounted(loadCourses)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div style="flex: 1; min-width: 0">
          <h2 style="margin: 0 0 6px; font-size: 20px">班级空间</h2>
          <p class="jw-muted" style="margin: 0">签到、提问、讨论都在这儿；点名由老师发起，抽到你会显示。</p>
        </div>
        <el-select
          v-model="courseId"
          placeholder="选择课程"
          style="width: 200px"
          @change="onCourseChange"
        >
          <el-option
            v-for="c in myCourses"
            :key="c.course_id"
            :label="`${c.name}（${c.teacher_name}）`"
            :value="c.course_id"
          />
        </el-select>
      </div>
      <el-empty v-if="myCourses.length === 0" description="还没有选课，先去选课中心选课" :image-size="72" />
    </el-card>

    <template v-if="courseId">
      <el-card shadow="never" style="margin-bottom: 12px">
        <template #header>
          课堂签到
          <el-tag v-if="openCheckin" size="small" type="success" effect="plain" style="margin-left: 8px">进行中</el-tag>
          <el-tag v-else size="small" type="info" effect="plain" style="margin-left: 8px">暂无进行中</el-tag>
        </template>

        <div v-if="openCheckin" class="checkin">
          <div class="checkin__info">
            <strong>{{ openCheckin.title }}</strong>
            <p class="jw-muted" style="margin: 4px 0 0; font-size: 12px">
              {{ openCheckin.opened_at }} 开始 · 截止 {{ openCheckin.closes_at }} · 已签
              {{ openCheckin.checked }}/{{ openCheckin.total }}
            </p>
          </div>
          <div v-if="!openCheckin.my_checked" class="checkin__input">
            <el-input v-model="code" maxlength="8" placeholder="4 位签到码" style="width: 130px" @keyup.enter="submitCheckin" />
            <el-button type="primary" :loading="busy" @click="submitCheckin">签到</el-button>
          </div>
          <el-tag v-else type="success">你已签到</el-tag>
        </div>
        <el-empty v-else description="老师发起签到后这里会出现输入框" :image-size="64" />

        <template v-if="checkins.length > 1">
          <el-divider content-position="left">历史签到</el-divider>
          <p v-for="c in checkins.slice(1)" :key="c.id" class="jw-muted history">
            {{ c.title }} · {{ c.opened_at }} · 已签 {{ c.checked }}/{{ c.total }}
            <el-tag v-if="c.my_checked" size="small" type="success" effect="plain">已签</el-tag>
            <el-tag v-else size="small" type="info" effect="plain">未签</el-tag>
          </p>
        </template>
      </el-card>

      <el-card shadow="never" style="margin-bottom: 12px">
        <template #header>
          课堂提问
          <span class="jw-muted" style="font-weight: 400; font-size: 13px">
            （{{ questions.length }} 条，待回答 {{ pendingQuestions.length }} 条）
          </span>
        </template>
        <div class="composer">
          <el-input v-model="askText" maxlength="1000" placeholder="把你的问题写清楚，例如：为什么链表删除要先找前驱？" @keyup.enter="ask" />
          <el-button type="primary" :loading="busy" @click="ask">提问</el-button>
        </div>
        <div v-for="q in questions" :key="q.id" class="item">
          <div class="item__head">
            <el-tag size="small" :type="q.status === 'answered' ? 'success' : 'warning'" effect="plain">
              {{ q.status === 'answered' ? '已回答' : '待回答' }}
            </el-tag>
            <span class="jw-muted" style="font-size: 12px">{{ q.student_name }} · {{ q.created_at }}</span>
          </div>
          <p class="item__body">{{ q.content }}</p>
          <div v-if="q.answer" class="item__answer">
            <strong>老师回答：</strong>{{ q.answer }}
            <span class="jw-muted" style="font-size: 12px"> · {{ q.answered_at }}</span>
          </div>
        </div>
        <el-empty v-if="questions.length === 0" description="还没有人提问，你可以第一个问" :image-size="64" />
      </el-card>

      <el-card shadow="never">
        <template #header>班级讨论（{{ discussions.length }} 条）</template>
        <div class="composer">
          <el-input v-model="discussText" maxlength="1000" placeholder="说点什么：作业卡在哪、想约自习、对课程的建议……" @keyup.enter="discuss" />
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
        <el-empty v-if="discussions.length === 0" description="还没有讨论，说句话开个头" :image-size="64" />
      </el-card>
    </template>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  gap: 12px;
  align-items: center;
}

.checkin {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

.checkin__info {
  flex: 1;
  min-width: 180px;
}

.checkin__input {
  display: flex;
  gap: 8px;
  align-items: center;
}

.history {
  margin: 6px 0;
  font-size: 13px;
}

.composer {
  display: flex;
  gap: 8px;
  margin-bottom: 10px;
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
  white-space: pre-wrap;
  word-break: break-word;
}

@media (max-width: 480px) {
  .head {
    flex-direction: column;
    align-items: stretch;
  }

  .head :deep(.el-select) {
    width: 100% !important;
  }

  .composer {
    flex-direction: column;
  }
}
</style>