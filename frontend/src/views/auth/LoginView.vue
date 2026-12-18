<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { HOME_BY_ROLE, useUserStore } from '@/stores/user'

interface DemoAccount {
  role: string
  username: string
  password: string
}

const store = useUserStore()
const router = useRouter()
const route = useRoute()

const form = reactive({ username: '', password: '' })
const loading = ref(false)

/** 演示环境专用：一键填充并登录；真实部署请移除或由环境变量关闭 */
const DEMO_ACCOUNTS: DemoAccount[] = [
  { role: '学生', username: '2024001', password: 'Demo@123' },
  { role: '教师', username: 'T2001', password: 'Demo@123' },
  { role: '管理员', username: 'admin', password: 'Demo@123' },
]

async function submit() {
  if (!form.username.trim() || !form.password) {
    ElMessage.warning('请输入账号和密码')
    return
  }

  loading.value = true
  try {
    const user = await store.login(form.username.trim(), form.password)
    // 只有在 redirect 属于本角色前缀时才按原地址跳转，避免越权地址被当成入口
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : ''
    const target = redirect.startsWith(`/${user.role}`) ? redirect : HOME_BY_ROLE[user.role]
    await router.replace(target)
    ElMessage.success(`欢迎回来，${user.real_name}`)
  } catch {
    // 错误提示由 http 拦截器统一给出
  } finally {
    loading.value = false
  }
}

function fill(account: DemoAccount) {
  form.username = account.username
  form.password = account.password
  void submit()
}
</script>

<template>
  <div class="login">
    <section class="login__intro">
      <h1>AI 赋能高校教务管理系统</h1>
      <p>一套系统承载学生、教师、教务三种角色。课程设计演示项目，数据全部虚构。</p>
      <ul>
        <li>学生：只看自己的课表、作业与成绩</li>
        <li>教师：建课、布置作业、录成绩</li>
        <li>管理员：审核课程、维护公告与知识库</li>
      </ul>
    </section>

    <section class="login__card">
      <h2>登录</h2>

      <el-form label-position="top" @submit.prevent="submit">
        <el-form-item label="账号（学号 / 工号 / 管理员账号）">
          <el-input v-model="form.username" placeholder="例如 2024001" autocomplete="username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            placeholder="演示口令 Demo@123"
            autocomplete="current-password"
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-button type="primary" :loading="loading" style="width: 100%" size="large" @click="submit">
          登录
        </el-button>
      </el-form>

      <p class="login__register">
        还没有账号？
        <el-link type="primary" :underline="false" @click="router.push('/register')">
          学生 / 教师注册
        </el-link>
      </p>

      <div class="login__demo">
        <p class="jw-muted">演示账号（虚构，密码均为 Demo@123）</p>
        <div class="login__demo-btns">
          <el-button v-for="account in DEMO_ACCOUNTS" :key="account.username" size="small" @click="fill(account)">
            {{ account.role }} · {{ account.username }}
          </el-button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.login {
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 48px;
  padding: 32px 24px;
  flex-wrap: wrap;
}

.login__intro {
  max-width: 420px;
}

.login__intro h1 {
  font-size: 28px;
  margin: 0 0 12px;
  line-height: 1.35;
}

.login__intro p {
  color: var(--jw-muted);
  line-height: 1.8;
  margin: 0 0 16px;
}

.login__intro ul {
  padding-left: 18px;
  color: var(--jw-muted);
  line-height: 2;
  font-size: 14px;
}

.login__card {
  width: 340px;
  background: var(--jw-surface);
  border: 1px solid var(--jw-border);
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 12px 30px rgba(80, 60, 40, 0.06);
}

.login__card h2 {
  margin: 0 0 16px;
  font-size: 20px;
}

.login__demo {
  margin-top: 20px;
  border-top: 1px dashed var(--jw-border);
  padding-top: 12px;
}

.login__register {
  margin: 12px 0 0;
  font-size: 13px;
  color: var(--jw-muted);
  text-align: center;
}

.login__demo-btns {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.login__demo-btns :deep(.el-button) {
  margin-left: 0;
}

@media (max-width: 767px) {
  .login {
    gap: 24px;
    padding: 24px 16px;
    align-items: flex-start;
  }

  .login__intro h1 {
    font-size: 22px;
  }

  .login__card {
    width: 100%;
  }
}
</style>