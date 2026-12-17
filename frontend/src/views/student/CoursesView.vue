<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { courseApi, enrollApi, type Course, type EnrollmentItem } from '@/api/course'
import { authApi } from '@/api/auth'
import { useUserStore } from '@/stores/user'

const store = useUserStore()

const courses = ref<Course[]>([])
const myEnrollments = ref<EnrollmentItem[]>([])
const semesters = ref<string[]>([])
const semester = ref<string>('')
const keyword = ref('')
const loading = ref(false)
const actingId = ref<number | null>(null)

const totalCredit = computed(() =>
  myEnrollments.value.reduce((sum, item) => sum + item.credit, 0).toFixed(1),
)

async function loadDicts() {
  try {
    const { data } = await authApi.dicts()
    semesters.value = data.semesters
    semester.value = data.semesters[0] ?? ''
  } catch {
    /* 拦截器已提示 */
  }
}

async function loadCourses() {
  loading.value = true
  try {
    const [courseRes, myRes] = await Promise.all([
      courseApi.list({ semester: semester.value || undefined, keyword: keyword.value || undefined }),
      enrollApi.my(semester.value || undefined),
    ])
    courses.value = courseRes.data
    myEnrollments.value = myRes.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function enroll(course: Course) {
  actingId.value = course.id
  try {
    const { data } = await enrollApi.enroll(course.id)
    ElMessage.success(`选课成功，剩余名额 ${data.remaining}`)
    await loadCourses()
  } catch {
    /* 失败原因由后端给出（已满/重复/未开放），拦截器已提示 */
  } finally {
    actingId.value = null
  }
}

async function drop(item: EnrollmentItem) {
  try {
    await ElMessageBox.confirm(`确定退掉《${item.name}》吗？`, '退课', { type: 'warning' })
  } catch {
    return
  }
  try {
    await enrollApi.drop(item.enrollment_id)
    ElMessage.success('已退课')
    await loadCourses()
  } catch {
    /* 拦截器已提示 */
  }
}

onMounted(async () => {
  await loadDicts()
  await loadCourses()
})
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div>
          <h2 style="margin: 0 0 6px; font-size: 20px">选课中心</h2>
          <p class="jw-muted" style="margin: 0">
            已选 <strong>{{ myEnrollments.length }}</strong> 门，共
            <strong>{{ totalCredit }}</strong> 学分。只能选"已通过审核"的课程，名额满或重复选择会给出具体原因。
          </p>
        </div>
        <el-tag effect="plain" type="info">{{ store.user?.real_name }}</el-tag>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <el-space wrap>
        <el-select v-model="semester" placeholder="学期" style="width: 160px" @change="loadCourses">
          <el-option v-for="s in semesters" :key="s" :label="s" :value="s" />
        </el-select>
        <el-input
          v-model="keyword"
          placeholder="课程名 / 课程号"
          clearable
          style="width: 200px"
          @keyup.enter="loadCourses"
        />
        <el-button @click="loadCourses">查询</el-button>
      </el-space>
    </el-card>

    <el-empty v-if="!loading && courses.length === 0" description="本学期暂无可选课程" />

    <el-row :gutter="12" v-loading="loading">
      <el-col v-for="course in courses" :key="course.id" :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="course-card">
          <div class="course-card__title">
            <span>{{ course.name }}</span>
            <el-tag v-if="course.is_enrolled" type="success" size="small">已选</el-tag>
            <el-tag v-else-if="course.remain === 0" type="info" size="small">已满</el-tag>
            <el-tag v-else type="warning" size="small">可选</el-tag>
          </div>
          <p class="jw-muted" style="margin: 6px 0">
            {{ course.code }} · {{ course.teacher_name }} · {{ course.credit }} 学分
          </p>
          <p class="jw-muted" style="margin: 0 0 8px">
            {{ course.schedule_text || '上课时间待定' }} ｜ 余量 {{ course.remain }}/{{ course.capacity }}
          </p>
          <p class="jw-muted desc">{{ course.description || '暂无课程简介' }}</p>

          <el-button
            v-if="course.is_enrolled"
            size="small"
            @click="drop(myEnrollments.find((e) => e.course_id === course.id)!)"
          >
            退课
          </el-button>
          <el-button
            v-else
            size="small"
            type="primary"
            :disabled="!course.can_enroll"
            :loading="actingId === course.id"
            @click="enroll(course)"
          >
            {{ course.remain === 0 ? '名额已满' : '选课' }}
          </el-button>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.course-card {
  margin-bottom: 12px;
}

.course-card__title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 16px;
}

.desc {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  margin-bottom: 10px;
}
</style>