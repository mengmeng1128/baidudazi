<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MOODS, moodApi, type Whisper } from '@/api/mood'

const whispers = ref<Whisper[]>([])
const filter = ref('pending')
const loading = ref(false)
const busy = ref(false)
const reason = reactive<Record<number, string>>({})

const tabs = [
  { id: 'pending', label: '待审核' },
  { id: 'approved', label: '已通过' },
  { id: 'rejected', label: '已驳回' },
  { id: '', label: '全部' },
]

const counts = computed(() => ({
  pending: whispers.value.filter((w) => w.status === 'pending').length,
}))

/** 空态引导：从「待审核」切到「全部」，看看学生都提交了什么。 */
function showAll() {
  filter.value = ''
  load()
}

function moodMeta(id: string) {
  return MOODS.find((m) => m.id === id) ?? MOODS[0]
}

async function load() {
  loading.value = true
  try {
    whispers.value = (await moodApi.adminList(filter.value || undefined)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function approve(w: Whisper) {
  busy.value = true
  try {
    await moodApi.adminReview(w.id, { status: 'approved' })
    ElMessage.success('已通过，本课老师可以看到这条心事')
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function reject(w: Whisper) {
  const text = (reason[w.id] ?? '').trim()
  if (!text) {
    ElMessage.warning('驳回要写理由，便于记录')
    return
  }
  busy.value = true
  try {
    await moodApi.adminReview(w.id, { status: 'rejected', reject_reason: text })
    reason[w.id] = ''
    ElMessage.success('已驳回')
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function detail(w: Whisper) {
  try {
    await ElMessageBox.alert(
      `${w.content}\n\n树洞 AI：${w.ai_reply}\n\n课程：${w.course_name} · 提交：${w.created_at}`,
      `${moodMeta(w.mood).emoji} ${moodMeta(w.mood).label} 的心事`,
      { confirmButtonText: '知道了' },
    )
  } catch {
    /* 关闭弹窗 */
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div style="flex: 1; min-width: 0">
          <h2 style="margin: 0 0 6px; font-size: 20px">树洞审核</h2>
          <p class="jw-muted" style="margin: 0">
            学生匿名写下的心事会先到你这里。通过后，本课老师就能在树洞里看到并回应；驳回时写一句理由，对方能看到这句说明。遇到让你担心的内容，请优先联系辅导员。
          </p>
        </div>
        <el-tag type="warning" effect="plain">待审核 {{ counts.pending }} 条</el-tag>
      </div>
      <div class="tabs">
        <el-button
          v-for="t in tabs"
          :key="t.id || 'all'"
          size="small"
          :type="filter === t.id ? 'primary' : 'default'"
          @click="filter = t.id; load()"
        >
          {{ t.label }}
        </el-button>
      </div>
    </el-card>

    <el-card v-for="w in whispers" :key="w.id" shadow="never" style="margin-bottom: 12px">
      <div class="row">
        <span class="mood">{{ moodMeta(w.mood).emoji }} {{ moodMeta(w.mood).label }}</span>
        <el-tag
          size="small"
          :type="w.status === 'approved' ? 'success' : w.status === 'rejected' ? 'danger' : 'warning'"
          effect="plain"
        >
          {{ w.status === 'approved' ? '已通过' : w.status === 'rejected' ? '已驳回' : '待审核' }}
        </el-tag>
        <el-tag size="small" effect="plain">{{ w.course_name }}</el-tag>
        <span class="jw-muted" style="font-size: 12px; margin-left: auto">{{ w.created_at }}</span>
      </div>
      <p class="content">{{ w.content }}</p>
      <p v-if="w.ai_reply" class="ai"><strong>树洞 AI：</strong>{{ w.ai_reply }}</p>
      <p v-if="w.reject_reason" class="jw-muted" style="margin: 8px 0 0; font-size: 13px">
        驳回理由：{{ w.reject_reason }}
      </p>
      <div v-if="w.status === 'pending'" class="actions">
        <el-input v-model="reason[w.id]" maxlength="128" placeholder="驳回理由（通过时可留空）" style="flex: 1; min-width: 160px" />
        <el-button size="small" @click="detail(w)">看详情</el-button>
        <el-button size="small" type="success" :loading="busy" @click="approve(w)">通过</el-button>
        <el-button size="small" type="danger" :loading="busy" @click="reject(w)">驳回</el-button>
      </div>
    </el-card>

    <el-card v-if="!loading && whispers.length === 0" shadow="never">
      <el-empty :description="filter === 'pending' ? '暂时没有待审核的心事，大家都还好' : '这个分类下还没有记录'">
        <el-button v-if="filter === 'pending'" type="primary" @click="showAll">查看学生提交</el-button>
        <el-button v-else @click="load">刷新一下</el-button>
      </el-empty>
    </el-card>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  gap: 12px;
  align-items: center;
}

.tabs {
  display: flex;
  gap: 8px;
  margin-top: 10px;
  flex-wrap: wrap;
}

.row {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.mood {
  font-size: 14px;
}

.content {
  margin: 8px 0 0;
  font-size: 15px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

.ai {
  margin: 10px 0 0;
  padding: 10px 12px;
  background: #f3f8f0;
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.7;
}

.actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
  flex-wrap: wrap;
  align-items: center;
}

@media (max-width: 480px) {
  .actions {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>