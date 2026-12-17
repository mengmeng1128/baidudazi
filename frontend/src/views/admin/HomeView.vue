<script setup lang="ts">
import { computed } from 'vue'
import { useUserStore } from '@/stores/user'

const store = useUserStore()
const name = computed(() => store.user?.real_name ?? '管理员')
</script>

<template>
  <div class="jw-page">
    <el-alert
      type="success"
      :closable="false"
      show-icon
      title="D1 骨架已连通：登录 → JWT → 角色守卫"
      description="概览数字在 D1 下午接真实计数接口，当前不写死假数据。"
      style="margin-bottom: 16px"
    />

    <el-card shadow="never" style="margin-bottom: 16px">
      <h2 style="margin: 0 0 8px; font-size: 20px">{{ name }}，教务概览</h2>
      <p class="jw-muted" style="margin: 0">
        轻量卡片展示待办规模，不做报表大屏（课程设计范围外）。
      </p>
    </el-card>

    <el-row :gutter="12">
      <el-col :xs="12" :sm="6">
        <el-card shadow="never"><el-statistic title="待审课程" value="—" /></el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="never"><el-statistic title="本学期开课" value="—" /></el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="never"><el-statistic title="在册学生" value="—" /></el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="never"><el-statistic title="教师人数" value="—" /></el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" style="margin-top: 16px">
      <template #header>D1 下午起依次开放</template>
      <ol class="jw-muted" style="line-height: 2; margin: 0; padding-left: 18px">
        <li>课程审核：待审列表 → 详情 → 通过 / 驳回（驳回必填意见）</li>
        <li>全部课程与用户列表、重置密码</li>
        <li>公告发布与按角色过滤</li>
        <li>知识库维护（AI 助教的数据来源）</li>
      </ol>
    </el-card>
  </div>
</template>