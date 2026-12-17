<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminReviewApi, type CommentItem } from '@/api/adminReview'

const items = ref<CommentItem[]>([])
const loading = ref(false)
const type = ref<string>('')
const keyword = ref('')
const hidden = ref<string>('')

async function load() {
  loading.value = true
  try {
    const { data } = await adminReviewApi.comments({
      type: type.value || undefined,
      keyword: keyword.value.trim() || undefined,
      hidden: hidden.value === '' ? undefined : hidden.value === '1',
    })
    items.value = data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function toggle(row: CommentItem) {
  try {
    await adminReviewApi.hideComment(row.type, row.id, !row.hidden)
    ElMessage.success(row.hidden ? '已恢复显示' : '已隐藏，学生端不再展示')
    await load()
  } catch {
    /* 拦截器已提示 */
  }
}

function typeLabel(t: string) {
  return t === 'question' ? '课堂提问' : '班级讨论'
}

const hiddenCount = computed(() => items.value.filter((x) => x.hidden).length)
const visibleCount = computed(() => items.value.length - hiddenCount.value)

onMounted(load)
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div>
          <h2 style="margin: 0 0 6px; font-size: 20px">评论审核</h2>
          <p class="jw-muted" style="margin: 0">
            班级空间里的提问与讨论都在这里汇总；隐藏后学生与教师都看不到该条，可随时恢复。
          </p>
        </div>
        <div class="stat-line">
          <el-tag type="success" effect="plain">可见 {{ visibleCount }}</el-tag>
          <el-tag type="danger" effect="plain">已隐藏 {{ hiddenCount }}</el-tag>
        </div>
      </div>
    </el-card>

    <el-card shadow="never">
      <div class="filters">
        <el-radio-group v-model="type" @change="load">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button value="question">提问</el-radio-button>
          <el-radio-button value="discussion">讨论</el-radio-button>
        </el-radio-group>
        <el-select v-model="hidden" style="width: 130px" @change="load">
          <el-option label="全部状态" value="" />
          <el-option label="仅已隐藏" value="1" />
          <el-option label="仅可见" value="0" />
        </el-select>
        <el-input
          v-model="keyword"
          placeholder="按内容关键词搜索"
          style="width: 220px"
          clearable
          @keyup.enter="load"
        />
        <el-button type="primary" plain @click="load">查询</el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="items"
        size="small"
        empty-text="暂无评论：学生在「班级空间」发提问或讨论后，会自动汇总到这里"
      >
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.type === 'question' ? 'warning' : 'info'" effect="plain">
              {{ typeLabel(row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="course_name" label="课程" width="130" />
        <el-table-column label="作者" width="130">
          <template #default="{ row }">{{ row.author_no }} {{ row.author_name }}</template>
        </el-table-column>
        <el-table-column prop="content" label="内容" min-width="260" show-overflow-tooltip />
        <el-table-column prop="created_at" label="时间" width="160" />
        <el-table-column label="状态" width="96">
          <template #default="{ row }">
            <el-tag size="small" :type="row.hidden ? 'danger' : 'success'" effect="plain">
              {{ row.hidden ? '已隐藏' : '可见' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button link :type="row.hidden ? 'primary' : 'danger'" @click="toggle(row)">
              {{ row.hidden ? '恢复' : '隐藏' }}
            </el-button>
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
.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 12px;
}
.stat-line {
  display: flex;
  gap: 8px;
  align-items: center;
}
</style>