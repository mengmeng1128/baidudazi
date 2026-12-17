<script setup lang="ts">
import { useRouter } from 'vue-router'

/**
 * 教师端统一页面头（与学生端「大标题 + 右上控件」保持一致）：
 * 替代 Element Plus 的老式 el-page-header 横条，去掉「← 返回」挤在标题左侧的观感。
 */
withDefaults(
  defineProps<{
    title: string
    desc?: string
    back?: string
    tag?: string
  }>(),
  { desc: '', back: '', tag: '' },
)

const router = useRouter()
</script>

<template>
  <el-card shadow="never" class="tph-card">
    <div class="tph">
      <div class="tph-main">
        <div class="tph-title-line">
          <h2>{{ title }}</h2>
          <el-tag v-if="tag" size="small" effect="plain" style="margin-left: 8px">{{ tag }}</el-tag>
        </div>
        <p v-if="desc" class="jw-muted tph-desc">{{ desc }}</p>
      </div>
      <div class="tph-extra">
        <el-button v-if="back" size="small" text @click="router.push(back)">← 返回</el-button>
        <slot name="extra" />
      </div>
    </div>
  </el-card>
</template>

<style scoped>
.tph-card {
  margin-bottom: 12px;
}
.tph {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
.tph-main {
  flex: 1;
  min-width: 0;
}
.tph-title-line {
  display: flex;
  align-items: center;
}
.tph-title-line h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  color: var(--jw-ink);
}
.tph-desc {
  margin: 6px 0 0;
}
.tph-extra {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}
@media (max-width: 767px) {
  .tph {
    flex-direction: column;
    align-items: stretch;
  }
  .tph-extra {
    justify-content: flex-start;
  }
}
</style>