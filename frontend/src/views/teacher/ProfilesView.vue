<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import { profileApi, type StudentProfile } from '@/api/teaching'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.id)
const courseName = String(route.query.name || '')

const rows = ref<StudentProfile[]>([])
const loading = ref(false)
const detail = ref<StudentProfile | null>(null)
const dialog = ref(false)

async function load() {
  if (!Number.isFinite(courseId) || courseId <= 0) {
    // 直接访问 /teacher/profiles 时没有课程号：回到中转页挑一门有学生的课
    await router.replace('/teacher/profiles')
    return
  }
  loading.value = true
  try {
    const { data } = await profileApi.byCourse(courseId)
    rows.value = data
  } catch {
    ElMessage.error('画像加载失败，请确认已选课学生存在')
  } finally {
    loading.value = false
  }
}

const total = computed(() => rows.value.length)
const avgScore = computed(() => {
  const list = rows.value.filter((r) => r.final_score !== null).map((r) => r.final_score as number)
  if (!list.length) return null
  return Math.round((list.reduce((a, b) => a + b, 0) / list.length) * 10) / 10
})
const warningCount = computed(() => rows.value.filter((r) => r.is_warning).length)
const submitRate = computed(() => {
  const all = rows.value.reduce((a, r) => a + r.assignment_total, 0)
  const done = rows.value.reduce((a, r) => a + r.submitted, 0)
  return all ? Math.round((done / all) * 100) : 0
})
const avgFocus = computed(() => {
  if (!rows.value.length) return 0
  return Math.round(rows.value.reduce((a, r) => a + r.focus_minutes, 0) / rows.value.length)
})

function level(r: StudentProfile) {
  if (r.is_warning) return '需预警'
  if (r.missing > 0 || r.late > 0) return '作业待跟进'
  return '状态良好'
}
function levelType(r: StudentProfile) {
  if (r.is_warning) return 'danger'
  if (r.missing > 0 || r.late > 0) return 'warning'
  return 'success'
}
function pct(a: number, b: number) {
  if (!b) return 0
  return Math.min(100, Math.round((a / b) * 100))
}

function openDetail(r: StudentProfile) {
  detail.value = r
  dialog.value = true
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <TeacherPageHead
      :title="`学生画像 · ${courseName || '本课程'}`"
      desc="按课聚合成绩、作业、专注、签到与树洞条数；低于 60 分标红预警，点行看完整画像。"
      :back="`/teacher/courses/${courseId}`"
    />

    <div class="stat-grid">
      <el-card shadow="never" class="stat">
        <div class="stat-label">在选学生</div>
        <div class="stat-value">{{ total }} <small>人</small></div>
      </el-card>
      <el-card shadow="never" class="stat">
        <div class="stat-label">平均总评</div>
        <div class="stat-value" :class="{ danger: avgScore !== null && avgScore < 60 }">
          {{ avgScore ?? '—' }}
        </div>
      </el-card>
      <el-card shadow="never" class="stat">
        <div class="stat-label">低于 60 分</div>
        <div class="stat-value" :class="{ danger: warningCount > 0 }">{{ warningCount }} <small>人</small></div>
      </el-card>
      <el-card shadow="never" class="stat">
        <div class="stat-label">作业提交率</div>
        <div class="stat-value">{{ submitRate }}<small>%</small></div>
      </el-card>
      <el-card shadow="never" class="stat">
        <div class="stat-label">本月人均专注</div>
        <div class="stat-value">{{ avgFocus }} <small>分钟</small></div>
      </el-card>
    </div>

    <el-alert
      type="info"
      :closable="false"
      show-icon
      style="margin-bottom: 12px"
      title="画像口径：总评 = 平时 40% + 期末 60%；作业按该课已发布作业计；专注为本月有效专注时长；树洞只显示条数不显示内容。"
    />

    <el-card shadow="never">
      <el-table :data="rows" size="small" empty-text="本课程暂无在选学生" @row-click="openDetail" style="width: 100%">
        <el-table-column prop="student_no" label="学号" width="100" />
        <el-table-column prop="name" label="姓名" width="82" />
        <el-table-column prop="class_name" label="班级" width="100" />
        <el-table-column label="总评" width="88">
          <template #default="{ row }">
            <span :class="{ danger: row.final_score !== null && row.final_score < 60 }">
              {{ row.final_score ?? '—' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="作业" width="120">
          <template #default="{ row }">
            {{ row.submitted }}/{{ row.assignment_total }}
            <el-tag v-if="row.missing > 0" size="small" type="danger" effect="plain">缺{{ row.missing }}</el-tag>
            <el-tag v-if="row.late > 0" size="small" type="warning" effect="plain">迟{{ row.late }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="专注" width="96">
          <template #default="{ row }">{{ row.focus_minutes }} 分</template>
        </el-table-column>
        <el-table-column label="签到" width="100">
          <template #default="{ row }">{{ row.checkin_done }}/{{ row.checkin_total }}</template>
        </el-table-column>
        <el-table-column prop="whispers" label="树洞" width="72" />
        <el-table-column label="画像" min-width="110">
          <template #default="{ row }">
            <el-tag size="small" :type="levelType(row)" effect="plain">{{ level(row) }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <div class="tip">点击任意一行查看该学生的完整画像与建议关注点。</div>
    </el-card>

    <el-dialog v-model="dialog" :title="detail ? `${detail.name}（${detail.student_no}）的画像` : ''" width="520px">
      <template v-if="detail">
        <div class="row-line">
          <span>总评</span>
          <b :class="{ danger: detail.final_score !== null && detail.final_score < 60 }">
            {{ detail.final_score ?? '暂无成绩' }}
          </b>
        </div>
        <div class="row-line">
          <span>作业提交</span>
          <b>{{ detail.submitted }}/{{ detail.assignment_total }}（缺 {{ detail.missing }}，迟交 {{ detail.late }}）</b>
        </div>
        <el-progress :percentage="pct(detail.submitted, detail.assignment_total)" :stroke-width="12" />
        <div class="row-line" style="margin-top: 14px">
          <span>本月专注</span><b>{{ detail.focus_minutes }} 分钟</b>
        </div>
        <div class="row-line">
          <span>课堂签到</span>
          <b>{{ detail.checkin_done }}/{{ detail.checkin_total }}</b>
        </div>
        <el-progress :percentage="pct(detail.checkin_done, detail.checkin_total)" :stroke-width="12" />
        <div class="row-line" style="margin-top: 14px">
          <span>树洞心事</span><b>{{ detail.whispers }} 条（已审核）</b>
        </div>
        <el-alert
          :type="detail.is_warning ? 'error' : detail.missing > 0 ? 'warning' : 'success'"
          :closable="false"
          show-icon
          style="margin-top: 14px"
          :title="
            detail.is_warning
              ? '建议：总评低于 60，可安排课后答疑并关注作业完成情况。'
              : detail.missing > 0
                ? '建议：有作业未交，可私信提醒并给出补交窗口。'
                : '状态良好，可在班级空间公开表扬以强化正反馈。'
          "
        />
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 12px;
}
.stat-label {
  font-size: 12px;
  color: #8a94a6;
}
.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #1f2d3d;
  margin-top: 4px;
}
.stat-value small {
  font-size: 12px;
  font-weight: 400;
  color: #8a94a6;
}
.danger {
  color: #f56c6c;
}
.tip {
  font-size: 12px;
  color: #8a94a6;
  margin-top: 8px;
}
.row-line {
  display: flex;
  justify-content: space-between;
  font-size: 14px;
  margin-bottom: 6px;
  color: #5c667a;
}
@media (max-width: 760px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>