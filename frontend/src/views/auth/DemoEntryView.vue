<script setup lang="ts">
/**
 * 演示入口 /demo
 * 用途：把链接发给老师/评委，点开直接进系统，不用输账号密码。
 * 做法：用公开在登录页上的演示账号自动登录（口令本就写在登录页，不构成额外泄露）。
 * 可用 ?role=teacher / ?role=admin 进入对应角色，便于分别演示。
 * 注意：演示入口会先清掉本地会话，保证以对应的演示账号进入。
 */
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { HOME_BY_ROLE, useUserStore, type Role } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const store = useUserStore()

const DEMO_ACCOUNT: Record<Role, { username: string; password: string; label: string }> = {
  student: { username: '2024001', password: 'Demo@123', label: '学生演示账号' },
  teacher: { username: 'T2001', password: 'Demo@123', label: '教师演示账号' },
  admin: { username: 'admin', password: 'Demo@123', label: '管理员演示账号' },
}

const status = ref('正在进入演示…')
const failed = ref(false)
const role = ref<Role>('student')

function pickRole(): Role {
  const q = String(route.query.role ?? '')
  return q === 'teacher' || q === 'admin' ? q : 'student'
}

async function enter(retry = 1) {
  role.value = pickRole()
  const account = DEMO_ACCOUNT[role.value]
  failed.value = false
  status.value = `正在以${account.label}进入…`
  try {
    store.clearSession()
    const user = await store.login(account.username, account.password)
    await router.replace(HOME_BY_ROLE[user.role])
  } catch {
    if (retry > 0) {
      // 免费实例休眠后首个请求可能 30~60 秒才唤醒，自动再试一次
      status.value = '系统正在唤醒（免费实例休眠后首次访问会慢一些），稍等重试…'
      window.setTimeout(() => void enter(retry - 1), 4000)
      return
    }
    failed.value = true
    status.value = '进入失败：服务器可能还在唤醒，或网络不稳定。点下面按钮重试，或直接去登录页。'
  }
}

onMounted(() => {
  void enter()
})
</script>

<template>
  <div class="demo">
    <div class="demo__card">
      <h1>AI 赋能高校教务管理系统</h1>
      <p class="demo__tip">演示入口：点开即进入，无需账号密码。</p>

      <p class="demo__status">{{ status }}</p>

      <div class="demo__actions">
        <el-button type="primary" :loading="!failed" @click="enter()">重新进入</el-button>
        <el-button plain @click="router.push('/login')">去登录页</el-button>
      </div>

      <p class="demo__note">
        想分别看三个角色：把链接末尾加上 <code>?role=teacher</code> 或 <code>?role=admin</code>。<br />
        本系统为课程设计演示，全部数据虚构，不接入真实教务数据。
      </p>
    </div>
  </div>
</template>

<style scoped>
.demo {
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.demo__card {
  width: 460px;
  max-width: 100%;
  background: var(--jw-surface);
  border: 1px solid var(--jw-border);
  border-radius: 16px;
  padding: 28px;
  box-shadow: 0 12px 30px rgba(80, 60, 40, 0.06);
  text-align: center;
}

.demo__card h1 {
  font-size: 22px;
  margin: 0 0 10px;
}

.demo__tip {
  color: var(--jw-muted);
  margin: 0 0 16px;
  font-size: 14px;
}

.demo__status {
  min-height: 22px;
  margin: 0 0 18px;
  font-size: 14px;
  color: var(--jw-text);
}

.demo__actions {
  display: flex;
  gap: 10px;
  justify-content: center;
  margin-bottom: 18px;
}

.demo__note {
  margin: 0;
  font-size: 12px;
  line-height: 1.9;
  color: var(--jw-muted);
}

.demo__note code {
  background: #f4ede4;
  border-radius: 4px;
  padding: 1px 5px;
}

@media (max-width: 767px) {
  .demo__card {
    padding: 22px 18px;
  }

  .demo__card h1 {
    font-size: 19px;
  }
}
</style>