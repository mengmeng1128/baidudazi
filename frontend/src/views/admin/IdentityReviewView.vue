<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminReviewApi, type IdentityItem } from '@/api/adminReview'

const items = ref<IdentityItem[]>([])
const loading = ref(false)
const status = ref<string>('pending')

const STATUSES = [
  { value: 'pending', label: '待审核' },
  { value: 'approved', label: '已通过' },
  { value: 'rejected', label: '已驳回' },
  { value: '', label: '全部' },
]

const pendingCount = computed(() => items.value.filter((x) => x.status === 'pending').length)

async function load() {
  loading.value = true
  try {
    const { data } = await adminReviewApi.identities(status.value || undefined)
    items.value = data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function roleLabel(role: string) {
  return role === 'teacher' ? '教师' : '学生'
}

function statusTag(s: string) {
  if (s === 'approved') return { type: 'success' as const, text: '已通过' }
  if (s === 'rejected') return { type: 'danger' as const, text: '已驳回' }
  return { type: 'warning' as const, text: '待审核' }
}

async function approve(row: IdentityItem) {
  try {
    await ElMessageBox.confirm(`确认通过「${row.real_name}」的身份申请？`, '审核通过', { type: 'info' })
  } catch {
    return
  }
  try {
    await adminReviewApi.reviewIdentity(row.id, true)
    ElMessage.success('已通过')
    await load()
  } catch {
    /* 拦截器已提示 */
  }
}

async function reject(row: IdentityItem) {
  let reason = ''
  try {
    const res = await ElMessageBox.prompt('驳回必须写清理由，申请人会看到这段说明', '驳回身份申请', {
      inputPlaceholder: '例如：材料不全，请补交院系证明',
      inputValidator: (v) => (v && v.trim().length >= 4 ? true : '至少写 4 个字'),
    })
    reason = res.value
  } catch {
    return
  }
  try {
    await adminReviewApi.reviewIdentity(row.id, false, reason)
    ElMessage.success('已驳回')
    await load()
  } catch {
    /* 拦截器已提示 */
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div>
          <h2 style="margin: 0 0 6px; font-size: 20px">身份审核</h2>
          <p class="jw-muted" style="margin: 0">
            学生转专业补录、教师开通任课权限等申请在这里核验；驳回必须写理由，申请人能看到。
          </p>
        </div>
        <el-tag v-if="status === 'pending'" type="warning" effect="plain">当前待审 {{ pendingCount }} 条</el-tag>
      </div>
    </el-card>

    <el-card shadow="never">
      <el-radio-group v-model="status" style="margin-bottom: 12px" @change="load">
        <el-radio-button v-for="s in STATUSES" :key="s.value" :value="s.value">{{ s.label }}</el-radio-button>
      </el-radio-group>

      <el-table v-loading="loading" :data="items" size="small" empty-text="没有符合条件的申请">
        <el-table-column prop="username" label="申请账号" width="110" />
        <el-table-column prop="real_name" label="姓名" width="90" />
        <el-table-column label="角色" width="80">
          <template #default="{ row }">
            <el-tag size="small" :type="row.role === 'teacher' ? 'primary' : 'info'" effect="plain">
              {{ roleLabel(row.role) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="申请说明" min-width="220" show-overflow-tooltip />
        <el-table-column prop="created_at" label="提交时间" width="160" />
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag size="small" :type="statusTag(row.status).type" effect="plain">{{ statusTag(row.status).text }}</el-tag>
            <div v-if="row.reject_reason" class="jw-muted" style="font-size: 12px; margin-top: 4px">
              {{ row.reject_reason }}
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button link type="primary" @click="approve(row)">通过</el-button>
              <el-button link type="danger" @click="reject(row)">驳回</el-button>
            </template>
            <span v-else class="jw-muted">{{ row.reviewed_at || '已处理' }}</span>
          </template>
        </el-table-column>
      </el-table>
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