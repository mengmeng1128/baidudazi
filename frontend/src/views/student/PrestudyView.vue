<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { prestudyApi, type Prestudy } from '@/api/prestudy'

const list = ref<Prestudy[]>([])
const loading = ref(false)
const busyId = ref<number | null>(null)

const total = computed(() => list.value.length)
const readCount = computed(() => list.value.filter((p) => p.is_read).length)
const rate = computed(() => (total.value ? Math.round((readCount.value / total.value) * 100) : 0))
const pending = computed(() => list.value.filter((p) => !p.is_read))

/** 建议完成时间已过且未读 → 标红提醒 */
function isOverdue(p: Prestudy): boolean {
  return !p.is_read && !!p.deadline && new Date(p.deadline.replace(' ', 'T')) < new Date()
}

async function load() {
  loading.value = true
  try {
    const res = await prestudyApi.my()
    list.value = res.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function markRead(p: Prestudy) {
  if (p.is_read || busyId.value) return
  busyId.value = p.id
  try {
    const res = await prestudyApi.markRead(p.id)
    p.is_read = true
    p.read_at = res.data.read_at
    ElMessage.success('已标记为已读，教师端能看到完成情况')
  } catch {
    /* 拦截器已提示 */
  } finally {
    busyId.value = null
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div>
          <h2 style="margin: 0 0 6px; font-size: 20px">课前预习</h2>
          <p class="jw-muted" style="margin: 0">
            老师上课前发的预习要点都在这儿。先看一眼再上课，听讲会轻松很多。
          </p>
        </div>
        <div class="head__stat">
          <el-progress type="circle" :percentage="rate" :width="76" />
          <div class="jw-muted" style="font-size: 12px; text-align: center; margin-top: 4px">
            已读 {{ readCount }} / {{ total }}
          </div>
        </div>
      </div>
      <el-alert
        v-if="pending.length"
        type="info"
        :closable="false"
        show-icon
        style="margin-top: 10px"
        :title="`还有 ${pending.length} 条预习没看，建议上课前过一遍`"
      />
    </el-card>

    <el-card v-for="p in list" :key="p.id" shadow="never" style="margin-bottom: 12px">
      <div class="row">
        <div class="row__main">
          <div class="row__title">
            <el-tag size="small" effect="plain">{{ p.course_name }}</el-tag>
            <strong>{{ p.title }}</strong>
            <el-tag v-if="p.is_read" size="small" type="success" effect="plain">已读</el-tag>
            <el-tag v-else-if="isOverdue(p)" size="small" type="danger" effect="plain">超时未读</el-tag>
            <el-tag v-else size="small" type="info" effect="plain">待读</el-tag>
          </div>
          <p class="row__deadline jw-muted">
            发布 {{ p.created_at }}
            <span v-if="p.deadline">· 建议 {{ p.deadline }} 前完成</span>
          </p>
          <p class="row__content">{{ p.content }}</p>
          <p v-if="p.resource_url" class="row__res">
            资料：
            <a v-if="p.resource_url.startsWith('http')" :href="p.resource_url" target="_blank" rel="noopener">
              {{ p.resource_url }}
            </a>
            <span v-else>{{ p.resource_url }}</span>
          </p>
          <p v-if="p.is_read && p.read_at" class="jw-muted" style="font-size: 12px; margin: 6px 0 0">
            你于 {{ p.read_at }} 标记已读
          </p>
        </div>
        <div class="row__action">
          <el-button
            v-if="!p.is_read"
            type="primary"
            size="small"
            :loading="busyId === p.id"
            @click="markRead(p)"
          >
            标记已读
          </el-button>
          <span v-else class="jw-muted" style="font-size: 12px">已读</span>
        </div>
      </div>
    </el-card>

    <el-card v-if="!loading && list.length === 0" shadow="never">
      <el-empty description="还没有预习任务，老师发布后会出现在这里" />
    </el-card>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  align-items: center;
  gap: 16px;
}

.head > div:first-child {
  flex: 1;
  min-width: 0;
}

.head__stat {
  flex: 0 0 96px;
}

.row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

.row__main {
  flex: 1;
  min-width: 0;
}

.row__title {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 15px;
}

.row__deadline {
  margin: 6px 0;
  font-size: 12px;
}

.row__content {
  margin: 0;
  font-size: 14px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.row__res {
  margin: 8px 0 0;
  font-size: 13px;
  word-break: break-all;
}

.row__action {
  flex: 0 0 auto;
  padding-top: 2px;
}

@media (max-width: 480px) {
  .row {
    flex-direction: column;
  }

  .row__action {
    align-self: flex-end;
  }
}
</style>