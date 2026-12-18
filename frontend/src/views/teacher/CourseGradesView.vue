<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { courseApi, type Course } from '@/api/course'
import { gradeApi, type CourseGradeItem } from '@/api/teaching'

const courses = ref<Course[]>([])
const courseId = ref<number | undefined>()
const rows = ref<(CourseGradeItem & { draftUsual: number | null; draftExam: number | null })[]>([])
const loading = ref(false)
const saving = ref(false)

const warningCount = computed(() => rows.value.filter((r) => preview(r) !== null && preview(r)! < 60).length)

/** 前端仅做预览，落库以后端生成列为准 */
function preview(row: { draftUsual: number | null; draftExam: number | null }): number | null {
  if (row.draftUsual === null || row.draftUsual === undefined) return null
  if (row.draftExam === null || row.draftExam === undefined) return null
  return Math.round((row.draftUsual * 0.4 + row.draftExam * 0.6) * 100) / 100
}

async function loadCourses() {
  const { data } = await courseApi.list({ mine: true })
  courses.value = data
  courseId.value = data[0]?.id
}

async function loadGrades() {
  if (!courseId.value) return
  loading.value = true
  try {
    const { data } = await gradeApi.course(courseId.value)
    rows.value = data.map((r) => ({ ...r, draftUsual: r.usual, draftExam: r.exam }))
  } catch {
    /* 拦截器已提示（非本人课程 403） */
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!courseId.value) return
  const items = rows.value
    .filter((r) => r.draftUsual !== null || r.draftExam !== null)
    .map((r) => ({ student_id: r.student_id, usual: r.draftUsual, exam: r.draftExam }))

  if (items.length === 0) {
    ElMessage.warning('还没有可保存的分数')
    return
  }

  saving.value = true
  try {
    const { data } = await gradeApi.save(courseId.value, items)
    if (data.failed.length > 0) {
      ElMessage.warning(`保存 ${data.updated} 条，${data.failed.length} 条失败：${data.failed[0].reason}`)
    } else {
      ElMessage.success(`已保存 ${data.updated} 条成绩`)
    }
    await loadGrades()
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await loadCourses()
  await loadGrades()
})
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div>
          <h2 style="margin: 0 0 6px; font-size: 20px">成绩录入</h2>
          <p class="jw-muted" style="margin: 0">
            总评 = 平时 40% + 期末 60%，保存后由教务系统统一计算；右侧为预览，可能与库内结果差 0.01 以内。
          </p>
        </div>
        <el-button type="primary" :loading="saving" @click="save">保存成绩</el-button>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <el-space wrap>
        <el-select v-model="courseId" placeholder="选择课程" style="width: 260px" @change="loadGrades">
          <el-option v-for="c in courses" :key="c.id" :label="`${c.name}（${c.code}）`" :value="c.id" />
        </el-select>
        <el-tag v-if="warningCount > 0" type="danger" effect="plain">
          预览中低于 60 分：{{ warningCount }} 人
        </el-tag>
        <span class="jw-muted">共 {{ rows.length }} 名已选学生</span>
      </el-space>
    </el-card>

    <el-card shadow="never">
      <el-table v-loading="loading" :data="rows" style="width: 100%">
        <el-table-column prop="student_no" label="学号" width="110" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="class_name" label="班级" min-width="110" />
        <el-table-column label="平时（40%）" width="150">
          <template #default="{ row }">
            <el-input-number v-model="row.draftUsual" :min="0" :max="100" :step="1" size="small" style="width: 120px" />
          </template>
        </el-table-column>
        <el-table-column label="期末（60%）" width="150">
          <template #default="{ row }">
            <el-input-number v-model="row.draftExam" :min="0" :max="100" :step="1" size="small" style="width: 120px" />
          </template>
        </el-table-column>
        <el-table-column label="预览总评" width="110">
          <template #default="{ row }">
            <span :style="{ color: preview(row) !== null && preview(row)! < 60 ? '#c45656' : undefined, fontWeight: 600 }">
              {{ preview(row) ?? '—' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="库内总评" width="110">
          <template #default="{ row }">
            <span :style="{ color: row.is_warning ? '#c45656' : undefined }">{{ row.final ?? '未录入' }}</span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && rows.length === 0" description="这门课还没有学生选课" />
    </el-card>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
</style>