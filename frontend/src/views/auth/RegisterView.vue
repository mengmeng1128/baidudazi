<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authApi, type PublicDicts, type RegisterPayload } from '@/api/auth'
import { HOME_BY_ROLE, useUserStore } from '@/stores/user'

const router = useRouter()
const store = useUserStore()

const role = ref<'student' | 'teacher'>('student')
const loading = ref(false)
const dicts = ref<PublicDicts>({ depts: [], majors: [] })
const loadingDicts = ref(false)

const TITLES = ['教授', '副教授', '讲师', '助教']
const YEARS = [2021, 2022, 2023, 2024, 2025, 2026]

const form = reactive({
  username: '',
  real_name: '',
  password: '',
  confirm: '',
  email: '',
  major_id: null as number | null,
  grade_year: 2024 as number,
  class_name: '',
  dept_id: null as number | null,
  title: '讲师',
})

const majors = computed(() => dicts.value.majors)

async function loadDicts() {
  loadingDicts.value = true
  try {
    const { data } = await authApi.publicDicts()
    dicts.value = data
  } catch {
    // 拦截器已提示；下拉留空时下面会拦住提交
  } finally {
    loadingDicts.value = false
  }
}

function validate(): string {
  const username = form.username.trim()
  if (username.length < 3) return '学号 / 工号至少 3 位'
  if (!/^[A-Za-z0-9_-]+$/.test(username)) return '学号 / 工号只能用字母、数字、下划线或短横线'
  if (!form.real_name.trim()) return '请填写姓名'
  if (form.password.length < 8) return '密码至少 8 位'
  if (form.password !== form.confirm) return '两次输入的密码不一致'
  if (role.value === 'student') {
    if (!form.major_id) return '请选择专业'
    if (!form.grade_year) return '请选择入学年份'
    if (!form.class_name.trim()) return '请填写班级，例如 计科2401'
  } else {
    if (!form.dept_id) return '请选择所属院系'
  }
  return ''
}

async function submit() {
  const problem = validate()
  if (problem) {
    ElMessage.warning(problem)
    return
  }

  const payload: RegisterPayload =
    role.value === 'student'
      ? {
          role: 'student',
          username: form.username.trim(),
          real_name: form.real_name.trim(),
          password: form.password,
          email: form.email.trim() || undefined,
          major_id: form.major_id,
          grade_year: form.grade_year,
          class_name: form.class_name.trim(),
        }
      : {
          role: 'teacher',
          username: form.username.trim(),
          real_name: form.real_name.trim(),
          password: form.password,
          email: form.email.trim() || undefined,
          dept_id: form.dept_id,
          title: form.title,
        }

  loading.value = true
  try {
    const { data } = await authApi.register(payload)
    store.setSession(data.access_token, data.user)
    ElMessage.success(`注册成功，已用 ${data.user.real_name} 登录`)
    await router.replace(HOME_BY_ROLE[data.user.role])
  } catch {
    // 错误提示由 http 拦截器统一给出（用户名已占用、专业不存在等）
  } finally {
    loading.value = false
  }
}

function switchRole(next: string | number | boolean) {
  role.value = next === 'teacher' ? 'teacher' : 'student'
  form.major_id = null
  form.dept_id = null
}

onMounted(loadDicts)
</script>

<template>
  <div class="reg">
    <section class="reg__intro">
      <h1>注册账号</h1>
      <p>
        学生与教师都可以自助注册，注册完成直接进入系统。管理员账号由教务统一发放，不在这里注册。
      </p>
      <ul>
        <li>学生：填学号、专业、班级，注册后即可选课、交作业</li>
        <li>教师：填工号、院系，注册后即可建课、布置作业</li>
        <li>密码只存 bcrypt 哈希，任何页面都不会显示明文</li>
      </ul>
    </section>

    <section class="reg__card">
      <h2>{{ role === 'student' ? '学生注册' : '教师注册' }}</h2>

      <div class="reg__switch">
        <el-radio-group :model-value="role" size="small" @change="switchRole">
          <el-radio-button value="student">我是学生</el-radio-button>
          <el-radio-button value="teacher">我是教师</el-radio-button>
        </el-radio-group>
      </div>

      <el-form label-position="top" @submit.prevent="submit">
        <el-form-item :label="role === 'student' ? '学号（注册后用于登录）' : '工号（注册后用于登录）'">
          <el-input v-model="form.username" placeholder="例如 2024101 / T2101" autocomplete="username" />
        </el-form-item>

        <el-form-item label="姓名">
          <el-input v-model="form.real_name" placeholder="真实姓名，用于课堂名单" autocomplete="name" />
        </el-form-item>

        <template v-if="role === 'student'">
          <el-form-item label="专业">
            <el-select
              v-model="form.major_id"
              placeholder="请选择专业"
              :loading="loadingDicts"
              style="width: 100%"
            >
              <el-option v-for="m in majors" :key="m.id" :label="m.name" :value="m.id" />
            </el-select>
          </el-form-item>

          <div class="reg__row">
            <el-form-item label="入学年份" class="reg__row-item">
              <el-select v-model="form.grade_year" style="width: 100%">
                <el-option v-for="y in YEARS" :key="y" :label="`${y} 级`" :value="y" />
              </el-select>
            </el-form-item>
            <el-form-item label="班级" class="reg__row-item">
              <el-input v-model="form.class_name" placeholder="例如 计科2401" maxlength="32" />
            </el-form-item>
          </div>
        </template>

        <template v-else>
          <el-form-item label="所属院系">
            <el-select
              v-model="form.dept_id"
              placeholder="请选择院系"
              :loading="loadingDicts"
              style="width: 100%"
            >
              <el-option v-for="d in dicts.depts" :key="d.id" :label="d.name" :value="d.id" />
            </el-select>
          </el-form-item>

          <el-form-item label="职称">
            <el-select v-model="form.title" style="width: 100%">
              <el-option v-for="t in TITLES" :key="t" :label="t" :value="t" />
            </el-select>
          </el-form-item>
        </template>

        <el-form-item label="密码（至少 8 位）">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            placeholder="至少 8 位，建议字母 + 数字"
            autocomplete="new-password"
          />
        </el-form-item>

        <el-form-item label="确认密码">
          <el-input
            v-model="form.confirm"
            type="password"
            show-password
            placeholder="再输一次"
            autocomplete="new-password"
            @keyup.enter="submit"
          />
        </el-form-item>

        <el-button type="primary" :loading="loading" size="large" style="width: 100%" @click="submit">
          注册并进入
        </el-button>
      </el-form>

      <p class="reg__login">
        已有账号？
        <el-link type="primary" :underline="false" @click="router.push('/login')">返回登录</el-link>
      </p>
    </section>
  </div>
</template>

<style scoped>
.reg {
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 48px;
  padding: 32px 24px;
  flex-wrap: wrap;
}

.reg__intro {
  max-width: 420px;
}

.reg__intro h1 {
  font-size: 28px;
  margin: 0 0 12px;
  line-height: 1.35;
}

.reg__intro p {
  color: var(--jw-muted);
  line-height: 1.8;
  margin: 0 0 16px;
}

.reg__intro ul {
  padding-left: 18px;
  color: var(--jw-muted);
  line-height: 2;
  font-size: 14px;
}

.reg__card {
  width: 360px;
  background: var(--jw-surface);
  border: 1px solid var(--jw-border);
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 12px 30px rgba(80, 60, 40, 0.06);
}

.reg__card h2 {
  margin: 0 0 12px;
  font-size: 20px;
}

.reg__switch {
  margin-bottom: 14px;
}

.reg__row {
  display: flex;
  gap: 10px;
}

.reg__row-item {
  flex: 1;
  min-width: 0;
}

.reg__login {
  margin: 12px 0 0;
  font-size: 13px;
  color: var(--jw-muted);
  text-align: center;
}

@media (max-width: 767px) {
  .reg {
    gap: 24px;
    padding: 24px 16px;
    align-items: flex-start;
  }

  .reg__intro h1 {
    font-size: 22px;
  }

  .reg__card {
    width: 100%;
  }
}
</style>