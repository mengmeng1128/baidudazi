<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import { authApi } from '@/api/auth'
import { courseApi } from '@/api/course'

interface DeptOption {
  id: number
  code: string
  name: string
}

const router = useRouter()
const depts = ref<DeptOption[]>([])
const semesters = ref<string[]>([])
const loading = ref(false)

const form = reactive({
  code: '',
  name: '',
  dept_id: undefined as number | undefined,
  semester: '',
  credit: 3,
  hours: 48,
  capacity: 40,
  schedule_text: '',
  description: '',
})

async function loadDicts() {
  const { data } = await authApi.dicts()
  depts.value = data.depts
  semesters.value = data.semesters
  form.semester = data.semesters[0] ?? ''
  form.dept_id = data.depts[0]?.id
}

async function submitDirectly() {
  await doSubmit(true)
}

async function saveDraft() {
  await doSubmit(false)
}

async function doSubmit(submit: boolean) {
  if (!form.code || !form.name || !form.dept_id || !form.semester) {
    ElMessage.warning('课程号、名称、院系、学期为必填')
    return
  }
  loading.value = true
  try {
    await courseApi.create({
      code: form.code.trim(),
      name: form.name.trim(),
      dept_id: form.dept_id,
      semester: form.semester,
      credit: Number(form.credit),
      hours: Number(form.hours),
      capacity: Number(form.capacity),
      schedule_text: form.schedule_text || null,
      description: form.description || null,
      submit,
    })
    ElMessage.success(submit ? '已提交审核，等待教务管理员处理' : '已存为草稿')
    router.push('/teacher/courses')
  } catch {
    /* 拦截器已提示（例如同学期课程号重复） */
  } finally {
    loading.value = false
  }
}

onMounted(loadDicts)
</script>

<template>
  <div class="jw-page">
    <TeacherPageHead
      title="新建课程"
      desc="填课程基本信息，提交后进入待审核，管理员通过后学生才能在选课中心看到。"
      back="/teacher/courses"
    />

    <el-alert
      type="info"
      :closable="false"
      show-icon
      title="提交后进入待审核状态，管理员通过后学生才能在选课中心看到这门课"
      description="若被驳回，驳回意见会显示在课程列表里，修改后可重新提交。"
      style="margin-bottom: 12px"
    />

    <el-card shadow="never">
      <el-form label-position="top" :model="form">
        <el-row :gutter="16">
          <el-col :xs="24" :sm="12">
            <el-form-item label="课程号（同学期内唯一，如 CS102）">
              <el-input v-model="form.code" maxlength="32" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12">
            <el-form-item label="课程名称">
              <el-input v-model="form.name" maxlength="64" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12">
            <el-form-item label="开课院系">
              <el-select v-model="form.dept_id" style="width: 100%">
                <el-option v-for="d in depts" :key="d.id" :label="d.name" :value="d.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12">
            <el-form-item label="学期">
              <el-select v-model="form.semester" style="width: 100%">
                <el-option v-for="s in semesters" :key="s" :label="s" :value="s" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6">
            <el-form-item label="学分">
              <el-input-number v-model="form.credit" :min="0.5" :max="20" :step="0.5" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6">
            <el-form-item label="学时">
              <el-input-number v-model="form.hours" :min="8" :max="200" :step="8" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6">
            <el-form-item label="容量（人数）">
              <el-input-number v-model="form.capacity" :min="1" :max="500" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6">
            <el-form-item label="上课时间地点（展示用）">
              <el-input v-model="form.schedule_text" placeholder="如 周二 3-4 节 · 教三201" maxlength="64" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="课程简介（会显示在选课卡片上）">
          <el-input v-model="form.description" type="textarea" :rows="3" maxlength="1000" show-word-limit />
        </el-form-item>

        <div style="display: flex; gap: 8px">
          <el-button type="primary" :loading="loading" @click="submitDirectly">提交审核</el-button>
          <el-button :loading="loading" @click="saveDraft">存草稿</el-button>
        </div>
      </el-form>
    </el-card>
  </div>
</template>