<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, type AuditItem } from '@/api/course'

const rows = ref<AuditItem[]>([])
const loading = ref(false)
const actingId = ref<number | null>(null)

async function load() {
  loading.value = true
  try {
    const { data } = await adminApi.pendingAudits()
    rows.value = data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function approve(row: AuditItem) {
  actingId.value = row.course_id
  try {
    await adminApi.audit(row.course_id, 'approve')
    ElMessage.success(`《${row.name}》已通过，学生现在可以选择`)
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    actingId.value = null
  }
}

async function reject(row: AuditItem) {
  let remark = ''
  try {
    const result = await ElMessageBox.prompt(
      `驳回《${row.name}》，请写明原因（必填，教师会看到）`,
      '驳回课程',
      {
        inputPlaceholder: '如：课程简介缺少先修要求，请补充后重新提交',
        inputValidator: (value: string) => (value && value.trim().length > 0 ? true : '驳回意见不能为空'),
        type: 'warning',
      },
    )
    remark = result.value.trim()
  } catch {
    return
  }

  actingId.value = row.course_id
  try {
    await adminApi.audit(row.course_id, 'reject', remark)
    ElMessage.success(`《${row.name}》已驳回，教师会看到你的意见`)
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    actingId.value = null
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 20px">课程审核</h2>
      <p class="jw-muted" style="margin: 0">
        教师提交的新课先到这里。通过后学生才可见；驳回必须写意见，教师修改后可重新提交。
      </p>
    </el-card>

    <el-card shadow="never">
      <el-table v-loading="loading" :data="rows" style="width: 100%">
        <el-table-column prop="code" label="课程号" width="100" />
        <el-table-column prop="name" label="课程名称" min-width="150" />
        <el-table-column prop="teacher_name" label="任课教师" width="110" />
        <el-table-column prop="credit" label="学分" width="70" />
        <el-table-column label="容量" width="90">
          <template #default="{ row }">{{ row.enrolled }}/{{ row.capacity }}</template>
        </el-table-column>
        <el-table-column prop="created_at" label="提交时间" min-width="160" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" :loading="actingId === row.course_id" @click="approve(row)">
              通过
            </el-button>
            <el-button link type="danger" :loading="actingId === row.course_id" @click="reject(row)">
              驳回
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && rows.length === 0" description="没有待审核的课程" />
    </el-card>
  </div>
</template>