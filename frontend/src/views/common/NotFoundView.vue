<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const store = useUserStore()
const router = useRouter()

const target = computed(() => (store.isLoggedIn ? store.homePath : '/login'))
</script>

<template>
  <div class="jw-page">
    <el-result icon="info" title="404 · 页面不存在" sub-title="地址可能写错了，或者这个功能还在排期里（D2 陆续上线）。">
      <template #extra>
        <el-button type="primary" @click="router.replace(target)">回到可用页面</el-button>
      </template>
    </el-result>
  </div>
</template>