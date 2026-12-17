<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { assignmentApi, type AssignmentItem } from '@/api/teaching'

const router = useRouter()
const items = ref<AssignmentItem[]>([])
const loading = ref(false)

const groups = computed(() => ({
  todo: items.value.filter((x) => !x.submitted),
  submitted: items.value.filter((x) => x.submitted && x.status !== 'reviewed'),
  reviewed: items.value.filter((x) => x.status === 'reviewed'),
}))

function deadlineText(item: AssignmentItem): string {
  const now = Date.now()
  const due = new Date(item.deadline.replace(/-/g, '/')).getTime()
  if (Number.isNaN(due)) return item.deadline
  const diff = due - now
  if (diff <= 0) return `已截止（${item.deadline}）`
  const hours = Math.floor(diff / 3600000)
  if (hours < 24) return `剩 ${hours} 小时 · ${item.deadline}`
  return `剩 ${Math.floor(hours / 24)} 天 · ${item.deadline}`
}

async function load() {
  loading.value = true
  try {
    const { data } = await assignmentApi.list()
    items.value = data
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
    <el-card shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 20px">我的作业</h2>
      <p class="jw-muted" style="margin: 0">
        待交 {{ groups.todo.length }} 份 ｜ 已交待批 {{ groups.submitted.length }} 份 ｜ 已批阅
        {{ groups.reviewed.length }} 份。截止后仍可提交，会标为迟交。
      </p>
    </el-card>

    <el-empty v-if="!loading && items.length === 0" description="所选课程还没有作业" />

    <el-card v-for="group in [
             { key: 'todo', label: '待交', list: groups.todo },
             { key: 'submitted', label: '已交待批', list: groups.submitted },
             { key: 'reviewed', label: '已批阅', list: groups.reviewed },
           ]" v-show="group.list.length > 0" :key="group.key" shadow="never" style="margin-bottom: 12px">
      <template #header>
        <span style="font-weight: 600">{{ group.label }}</span>
        <el-tag size="small" style="margin-left: 8px">{{ group.list.length }}</el-tag>
      </template>

      <div v-for="item in group.list" :key="item.id" class="row" @click="router.push(`/student/assignments/${item.id}`)">
        <div class="row__main">
          <div class="row__title">
            {{ item.title }}
            <el-tag v-if="item.is_late" size="small" type="warning">迟交</el-tag>
            <el-tag v-if="item.status === 'reviewed'" size="small" type="success">
              {{ item.score }} 分
            </el-tag>
          </div>
          <div class="jw-muted">{{ item.course_name }} ｜ {{ deadlineText(item) }}</div>
        </div>
        <el-button link type="primary">{{ item.submitted ? '查看' : '去完成' }}</el-button>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px dashed var(--jw-border);
  cursor: pointer;
}

.row:last-child {
  border-bottom: none;
}

.row__title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  margin-bottom: 4px;
}
</style>