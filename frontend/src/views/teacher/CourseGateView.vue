<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { courseApi } from '@/api/course'

/**
 * 教师端一级入口中转页：
 * 侧栏直接点「班级 / 画图 / 视频 / 预习 / 树洞 / 画像 / 分组」时，先取教师自己的课程，
 * 自动选中第一门，再 replace 到对应课程子页面（/teacher/courses/{id}/xxx）。
 * 这样扩展功能不必再藏在「课程详情 → 顶部小按钮」里。
 */
const FEATURE_LABEL: Record<string, string> = {
  prestudy: '课前预习',
  classroom: '班级空间',
  drawings: '在线评图',
  videos: '课程视频',
  resources: '课程资料',
  mood: '情绪树洞',
  profiles: '学生画像',
  groups: '班级分组',
}

const route = useRoute()
const router = useRouter()
const feature = String(route.meta.feature ?? '')
const label = FEATURE_LABEL[feature] ?? '课程功能'
const empty = ref(false)

onMounted(async () => {
  try {
    const { data } = await courseApi.list({ mine: true })
    if (!data.length) {
      empty.value = true
      return
    }
    // 优先挑「已审核通过且已有学生」的课：待审/空课会让画像、分组看起来像没数据
    const pick =
      data.find((c) => c.status === 'approved' && (c.enrolled ?? 0) > 0) ??
      data.find((c) => c.status === 'approved') ??
      data[0]
    await router.replace({ path: `/teacher/courses/${pick.id}/${feature}`, query: { name: pick.name } })
  } catch {
    empty.value = true
  }
})
</script>

<template>
  <div class="jw-page">
    <el-card shadow="never">
      <el-empty v-if="empty" :description="`还没有课程，先到「课程」里建一门，再来使用${label}`">
        <el-button type="primary" @click="router.push('/teacher/courses')">去建课</el-button>
      </el-empty>
      <div v-else v-loading="true" class="gate-loading">
        <p class="jw-muted">正在打开{{ label }}…</p>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.gate-loading {
  min-height: 160px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>