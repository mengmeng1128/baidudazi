<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const store = useUserStore()
const router = useRouter()

const homePath = computed(() => store.homePath)

function goHome() {
  router.replace(homePath.value)
}
</script>

<template>
  <div class="jw-page">
    <el-result icon="warning" title="403 · 无权限访问" sub-title="这个页面不属于你当前的角色，请不要跨角色访问。">
      <template #extra>
        <el-button type="primary" @click="goHome">回到我的首页</el-button>
        <el-button @click="router.replace('/login')">切换账号</el-button>
      </template>
    </el-result>
    <p class="jw-muted" style="text-align: center">
      当前登录：{{ store.user?.real_name ?? '未登录' }}（{{ store.user?.role ?? '-' }}）
    </p>
  </div>
</template>