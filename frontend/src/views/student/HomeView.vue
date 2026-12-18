<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { assignmentApi, gradeApi, type AssignmentItem, type MyGradeSummary } from '@/api/teaching'
import { enrollApi, type EnrollmentItem } from '@/api/course'

const router = useRouter()
const store = useUserStore()
const name = computed(() => store.user?.real_name ?? '同学')

const assignments = ref<AssignmentItem[]>([])
const grades = ref<MyGradeSummary | null>(null)
const enrollments = ref<EnrollmentItem[]>([])
const loading = ref(false)

/** 待交作业：未提交的按截止时间升序，只展示前 3 条 */
const pending = computed(() => assignments.value.filter((a) => !a.submitted))
const pendingTop = computed(() =>
  [...pending.value].sort((a, b) => a.deadline.localeCompare(b.deadline)).slice(0, 3),
)

const gradeItems = computed(() => grades.value?.items ?? [])
const scored = computed(() => gradeItems.value.filter((g) => g.final !== null))
const warnings = computed(() => gradeItems.value.filter((g) => g.is_warning))
const recentGrades = computed(() => scored.value.slice(0, 3))

/** 我选的课：退课记录（status=dropped）不计入课表 */
const myCourses = computed(() => enrollments.value.filter((e) => e.status !== 'dropped'))

function deadlineLabel(deadline: string, isLate: boolean): string {
  if (isLate) return '已迟交'
  const target = new Date(deadline.replace(' ', 'T')).getTime()
  if (Number.isNaN(target)) return deadline
  const diff = target - Date.now()
  if (diff <= 0) return '已截止'
  const hours = Math.floor(diff / 3600000)
  if (hours < 24) return `剩 ${Math.max(hours, 1)} 小时`
  return `剩 ${Math.ceil(hours / 24)} 天`
}

function deadlineType(deadline: string, isLate: boolean): 'danger' | 'warning' | 'info' {
  if (isLate) return 'danger'
  const target = new Date(deadline.replace(' ', 'T')).getTime()
  if (Number.isNaN(target)) return 'info'
  const diff = target - Date.now()
  if (diff <= 0) return 'danger'
  return diff < 24 * 3600000 ? 'warning' : 'info'
}

async function load() {
  loading.value = true
  try {
    const [a, g, e] = await Promise.all([assignmentApi.list(), gradeApi.my(), enrollApi.my()])
    assignments.value = a.data
    grades.value = g.data
    enrollments.value = e.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-alert
      v-if="warnings.length > 0"
      type="warning"
      :closable="false"
      show-icon
      :title="`有 ${warnings.length} 门课程低于 60 分`"
      :description="`${warnings.map((w) => `${w.name} ${w.final}`).join('、')}。到「成绩与学情」查看建议，先找任课教师确认补交或补考方案。`"
      style="margin-bottom: 12px"
    />
    <el-alert
      v-else
      type="success"
      :closable="false"
      show-icon
      title="教务主线已接通：登录 → 选课 → 作业 → 成绩 → 预警"
      description="点右下角「助教」可随时提问，下面的卡片可进入专注与萌宠。"
      style="margin-bottom: 12px"
    />

    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="hello">
        <div>
          <h2 style="margin: 0; font-size: 20px">{{ name }}，今天从这里开始</h2>
          <p class="jw-muted" style="margin: 6px 0 0">
            只放你自己的待办：待交作业、成绩与预警、我选的课。管理类菜单不会出现在这里。
          </p>
        </div>
        <div class="hello__actions">
          <el-button type="primary" @click="router.push('/student/focus')">开始专注</el-button>
          <el-button @click="router.push('/student/pet')">我的萌宠</el-button>
          <el-button plain @click="router.push('/student/assistant')">问助教</el-button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12">
      <el-col :xs="24" :sm="8" style="margin-bottom: 12px">
        <el-card shadow="never" class="tile">
          <template #header>
            <div class="tile__head">
              <span>待交作业</span>
              <el-tag v-if="pending.length" type="danger" size="small" effect="plain">{{ pending.length }} 项</el-tag>
              <el-tag v-else size="small" type="success" effect="plain">已清空</el-tag>
            </div>
          </template>

          <div v-if="pendingTop.length === 0" class="empty">
            <span class="empty__mark">✓</span>
            <span>没有待交作业，保持住</span>
          </div>
          <div
            v-for="a in pendingTop"
            :key="a.id"
            class="row"
            @click="router.push(`/student/assignments/${a.id}`)"
          >
            <div class="row__main">
              <div class="row__title">{{ a.title }}</div>
              <div class="row__sub">{{ a.course_name }}</div>
            </div>
            <el-tag size="small" :type="deadlineType(a.deadline, a.is_late)" effect="plain">
              {{ deadlineLabel(a.deadline, a.is_late) }}
            </el-tag>
          </div>
          <el-button
            v-if="pending.length > 3"
            text
            size="small"
            style="margin-top: 6px"
            @click="router.push('/student/assignments')"
          >
            还有 {{ pending.length - 3 }} 项，查看全部
          </el-button>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="8" style="margin-bottom: 12px">
        <el-card shadow="never" class="tile">
          <template #header>
            <div class="tile__head">
              <span>最近成绩</span>
              <el-tag
                v-if="grades?.avg_score !== null && grades?.avg_score !== undefined"
                size="small"
                effect="plain"
              >
                均分 {{ grades.avg_score }}
              </el-tag>
              <el-tag v-else size="small" type="info" effect="plain">未出分</el-tag>
            </div>
          </template>

          <div v-if="recentGrades.length === 0" class="empty">
            <span class="empty__mark">…</span>
            <span>还没有出分的课程</span>
          </div>
          <div
            v-for="g in recentGrades"
            :key="g.course_id"
            class="row"
            @click="router.push('/student/grades')"
          >
            <div class="row__main">
              <div class="row__title">{{ g.name }}</div>
              <div class="row__sub">{{ g.teacher_name }} · {{ g.credit }} 学分</div>
            </div>
            <span class="score" :class="{ 'score--warn': g.is_warning }">{{ g.final }}</span>
          </div>
          <div v-if="warnings.length" class="warn-line">
            {{ warnings.length }} 门低于 60 分，点卡片查看学情
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="8" style="margin-bottom: 12px">
        <el-card shadow="never" class="tile">
          <template #header>
            <div class="tile__head">
              <span>我选的课</span>
              <el-tag size="small" effect="plain">{{ myCourses.length }} 门</el-tag>
            </div>
          </template>

          <div v-if="myCourses.length === 0" class="empty">
            <span class="empty__mark">＋</span>
            <span>还没选课，去选课中心看看</span>
          </div>
          <div v-for="c in myCourses" :key="c.course_id" class="row">
            <div class="row__main">
              <div class="row__title">{{ c.name }}</div>
              <div class="row__sub">{{ c.schedule_text ?? '未填写上课时间' }} · {{ c.teacher_name }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never">
      <template #header>这条主线目前走到哪一步</template>
      <el-steps :active="4" align-center finish-status="success">
        <el-step title="登录与角色隔离" description="bcrypt + JWT + 双重守卫" />
        <el-step title="建课审核与选课" description="状态机 + 三重校验" />
        <el-step title="作业成绩与预警" description="提交 / 批阅 / 40:60 总评" />
        <el-step title="AI 助教 / 专注萌宠" description="降级可用 / 服务端结算" />
      </el-steps>
    </el-card>
  </div>
</template>

<style scoped>
.hello {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
}

.hello__actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.tile__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 0;
  border-bottom: 1px dashed var(--jw-border);
  cursor: pointer;
}

.row:last-child {
  border-bottom: none;
}

.row__main {
  flex: 1;
  min-width: 0;
}

.row__title {
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.row__sub {
  font-size: 12px;
  color: var(--jw-muted);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.score {
  font-size: 18px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--jw-primary);
}

.score--warn {
  color: #d9534f;
}

.warn-line {
  margin-top: 8px;
  font-size: 12px;
  color: #b07a3a;
}

.empty {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 16px 0;
  color: var(--jw-muted);
  font-size: 13px;
}

.empty__mark {
  font-size: 16px;
  color: var(--jw-primary);
}
</style>