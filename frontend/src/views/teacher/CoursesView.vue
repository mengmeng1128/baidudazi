<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { courseApi, type Course, type CourseStatus } from '@/api/course'

const router = useRouter()
const rows = ref<Course[]>([])
const loading = ref(false)

const STATUS_META: Record<CourseStatus, { text: string; type: 'info' | 'warning' | 'success' | 'danger' }> = {
  draft: { text: '草稿', type: 'info' },
  pending: { text: '待审核', type: 'warning' },
  approved: { text: '已通过', type: 'success' },
  rejected: { text: '已驳回', type: 'danger' },
  archived: { text: '已归档', type: 'info' },
}

async function load() {
  loading.value = true
  try {
    const { data } = await courseApi.list({ mine: true })
    rows.value = data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div>
          <h2 style="margin: 0 0 6px; font-size: 20px">我的课程</h2>
          <p class="jw-muted" style="margin: 0">
            新建课程提交后进入"待审核"，管理员通过后学生才能选；被驳回的课程可修改后重新提交。
          </p>
        </div>
        <el-button type="primary" @click="router.push('/teacher/courses/new')">新建课程</el-button>
      </div>
    </el-card>

    <el-card shadow="never">
      <el-table v-loading="loading" :data="rows" style="width: 100%">
        <el-table-column prop="code" label="课程号" width="100" />
        <el-table-column prop="name" label="课程名称" min-width="140" />
        <el-table-column prop="credit" label="学分" width="70" />
        <el-table-column label="选课" width="100">
          <template #default="{ row }">{{ row.enrolled }}/{{ row.capacity }}</template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="STATUS_META[row.status as CourseStatus].type" size="small">
              {{ STATUS_META[row.status as CourseStatus].text }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="说明" min-width="180">
          <template #default="{ row }">
            <span class="jw-muted">{{ row.reject_reason || row.schedule_text || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="router.push(`/teacher/courses/${row.id}`)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && rows.length === 0" description="还没有课程，点右上角新建一门" />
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