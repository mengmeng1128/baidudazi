<script setup lang="ts">
import { computed } from 'vue'
import { useUserStore } from '@/stores/user'

const store = useUserStore()
const name = computed(() => store.user?.real_name ?? '老师')
</script>

<template>
  <div class="jw-page">
    <el-alert
      type="success"
      :closable="false"
      show-icon
      title="D1 骨架已连通：登录 → JWT → 角色守卫"
      description="教师端下一步接课程与批阅；当前不展示任何未接通的统计数字。"
      style="margin-bottom: 16px"
    />

    <el-card shadow="never" style="margin-bottom: 16px">
      <h2 style="margin: 0 0 8px; font-size: 20px">{{ name }}老师，工作台</h2>
      <p class="jw-muted" style="margin: 0">
        这里第一屏只回答一件事：有什么在等你处理（待审课程、待批作业、成绩未录完）。
      </p>
    </el-card>

    <el-row :gutter="12">
      <el-col :xs="24" :sm="8">
        <el-card shadow="never">
          <template #header>待审核课程</template>
          <el-empty :image-size="60" description="D1 下午：建课后进入待审，管理员通过才可被选" />
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="8">
        <el-card shadow="never">
          <template #header>待批阅作业</template>
          <el-empty :image-size="60" description="D2：提交列表 + 分数 + 文字评语 + AI 鼓励反馈" />
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="8">
        <el-card shadow="never">
          <template #header>成绩录入</template>
          <el-empty :image-size="60" description="D2：表格内联编辑，总评按 40/60 自动生成" />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" style="margin-top: 16px">
      <template #header>课程状态机（建课 → 审核）</template>
      <el-space wrap>
        <el-tag effect="plain">draft 草稿</el-tag>
        <span class="jw-muted">→</span>
        <el-tag type="warning" effect="plain">pending 待审</el-tag>
        <span class="jw-muted">→</span>
        <el-tag type="success" effect="plain">approved 通过（学生可选）</el-tag>
        <span class="jw-muted">/</span>
        <el-tag type="danger" effect="plain">rejected 驳回（带意见，可改后重提）</el-tag>
      </el-space>
    </el-card>
  </div>
</template>