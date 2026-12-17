<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { courseApi, type Course } from '@/api/course'
import { assignmentApi, type AssignmentItem } from '@/api/teaching'
import { classGroupApi, type ClassGroup } from '@/api/classGroup'

const router = useRouter()
const courses = ref<Course[]>([])
const courseId = ref<number | undefined>()
const items = ref<AssignmentItem[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)

const groups = ref<ClassGroup[]>([])
const distVisible = ref(false)
const distRow = ref<AssignmentItem | null>(null)
const distIds = ref<number[]>([])
const distSaving = ref(false)

const form = reactive({
  course_id: undefined as number | undefined,
  title: '',
  content: '',
  deadline: '',
})

async function loadCourses() {
  const { data } = await courseApi.list({ mine: true })
  courses.value = data
  courseId.value = data[0]?.id
}

async function loadAssignments() {
  loading.value = true
  try {
    const { data } = await assignmentApi.list(courseId.value)
    items.value = data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function openDialog() {
  form.course_id = courseId.value ?? courses.value[0]?.id
  form.title = ''
  form.content = ''
  form.deadline = ''
  dialogVisible.value = true
}

async function create() {
  if (!form.course_id || !form.title.trim() || !form.content.trim() || !form.deadline) {
    ElMessage.warning('课程、标题、要求、截止时间都要填')
    return
  }
  saving.value = true
  try {
    await assignmentApi.create({
      course_id: form.course_id,
      title: form.title.trim(),
      content: form.content.trim(),
      deadline: form.deadline,
    })
    ElMessage.success('作业已发布，学生现在可以提交')
    dialogVisible.value = false
    await loadAssignments()
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

async function loadGroups() {
  if (!courseId.value) return
  try {
    const { data } = await classGroupApi.list(courseId.value)
    groups.value = data
  } catch {
    /* 拦截器已提示 */
  }
}

async function courseChanged() {
  await loadAssignments()
  await loadGroups()
}

async function openDistribute(row: AssignmentItem) {
  distRow.value = row
  distIds.value = []
  distVisible.value = true
  try {
    const { data } = await classGroupApi.targets(row.id)
    distIds.value = data.targets.map((t) => t.class_id)
  } catch {
    /* 拦截器已提示 */
  }
}

async function saveDistribute() {
  if (!distRow.value) return
  distSaving.value = true
  try {
    const { data } = await classGroupApi.distribute(distRow.value.id, distIds.value)
    ElMessage.success(data.visible_to_all ? '已撤销分发，恢复全课可见' : `已分发到 ${data.targets.length} 个分组`)
    distVisible.value = false
  } catch {
    /* 拦截器已提示 */
  } finally {
    distSaving.value = false
  }
}

onMounted(async () => {
  await loadCourses()
  await loadAssignments()
  await loadGroups()
})
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div>
          <h2 style="margin: 0 0 6px; font-size: 20px">作业管理</h2>
          <p class="jw-muted" style="margin: 0">
            发布作业后学生即可看到；截止后提交会标记迟交，截止前重复提交是覆盖更新。
          </p>
        </div>
        <el-button type="primary" @click="openDialog">发布作业</el-button>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <el-select v-model="courseId" placeholder="选择课程" style="width: 260px" @change="courseChanged">
        <el-option v-for="c in courses" :key="c.id" :label="`${c.name}（${c.code}）`" :value="c.id" />
      </el-select>
    </el-card>

    <el-card shadow="never">
      <el-table v-loading="loading" :data="items" style="width: 100%">
        <el-table-column prop="title" label="作业标题" min-width="160" />
        <el-table-column prop="course_name" label="课程" width="130" />
        <el-table-column prop="deadline" label="截止时间" min-width="160" />
        <el-table-column label="提交/待批" width="110">
          <template #default="{ row }">{{ row.submitted_count }} / {{ row.pending_count }}</template>
        </el-table-column>
        <el-table-column label="操作" width="170" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="router.push(`/teacher/assignments/${row.id}/submissions`)">
              批阅
            </el-button>
            <el-button link type="warning" @click="openDistribute(row)">分发</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && items.length === 0" description="这门课还没有作业" />
    </el-card>

    <el-dialog v-model="dialogVisible" title="发布作业" width="560px">
      <el-form label-position="top">
        <el-form-item label="课程">
          <el-select v-model="form.course_id" style="width: 100%">
            <el-option v-for="c in courses" :key="c.id" :label="`${c.name}（${c.code}）`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="form.title" maxlength="128" placeholder="如 第 3 章 树与遍历" />
        </el-form-item>
        <el-form-item label="作业要求（助教据此给提示，不会直接给答案）">
          <el-input v-model="form.content" type="textarea" :rows="4" maxlength="5000" show-word-limit />
        </el-form-item>
        <el-form-item label="截止时间">
          <el-date-picker
            v-model="form.deadline"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择截止时间"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="create">发布</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="distVisible" :title="`分发作业：${distRow?.title ?? ''}`" width="480px">
      <el-alert
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 12px"
        title="不勾任何分组 = 全课可见；只勾分组后，仅这些分组的学生能看到该作业。"
      />
      <div v-if="groups.length === 0" class="jw-muted">
        这门课还没有分组，先去课程详情 →「班级分组」创建。
      </div>
      <el-checkbox-group v-else v-model="distIds">
        <el-checkbox v-for="g in groups" :key="g.id" :value="g.id" :label="g.id" style="display: block">
          {{ g.name }}（{{ g.member_count }} 人）
        </el-checkbox>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="distVisible = false">取消</el-button>
        <el-button type="primary" :loading="distSaving" @click="saveDistribute">保存分发</el-button>
      </template>
    </el-dialog>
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