<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import http from '@/api/http'
import { classGroupApi, type ClassGroup } from '@/api/classGroup'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.id)
const courseName = String(route.query.name || '')

interface StudentLite {
  student_id: number
  student_no: string
  name: string
}

const students = ref<StudentLite[]>([])
const groups = ref<ClassGroup[]>([])
const loading = ref(false)
const saving = ref(false)
const form = reactive({ name: '', note: '', ids: [] as number[] })

async function load() {
  if (!Number.isFinite(courseId) || courseId <= 0) {
    // 直接访问 /teacher/groups 时没有课程号：回到中转页挑一门有学生的课
    await router.replace('/teacher/groups')
    return
  }
  loading.value = true
  try {
    const [s, g] = await Promise.all([
      http.get<StudentLite[]>(`/courses/${courseId}/students`),
      classGroupApi.list(courseId),
    ])
    students.value = s.data
    groups.value = g.data
  } catch {
    ElMessage.error('分组数据加载失败')
  } finally {
    loading.value = false
  }
}

async function create() {
  if (!form.name.trim()) {
    ElMessage.warning('先给分组起个名字，例如「1 班」')
    return
  }
  if (!form.ids.length) {
    ElMessage.warning('至少选一个学生')
    return
  }
  saving.value = true
  try {
    await classGroupApi.create(courseId, {
      name: form.name.trim(),
      note: form.note.trim() || null,
      student_ids: form.ids,
    })
    ElMessage.success('分组已创建，可在作业管理里按组分发')
    form.name = ''
    form.note = ''
    form.ids = []
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <TeacherPageHead
      :title="`班级分组 · ${courseName || '本课程'}`"
      desc="分组只用于按组发作业：上游仍是教务选课名单，这里不改选课关系。"
      :back="`/teacher/courses/${courseId}`"
    />

    <el-alert
      type="info"
      :closable="false"
      show-icon
      style="margin-bottom: 12px"
      title="分组只用于按组发作业：上游仍是教务选课名单，这里不改选课关系。作业分发后，未在目标组的学生看不到该作业。"
    />

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>新建分组</template>
      <el-form label-position="top">
        <el-form-item label="分组名称">
          <el-input v-model="form.name" maxlength="32" placeholder="如 1 班 / 实验班 / 提高组" style="max-width: 320px" />
        </el-form-item>
        <el-form-item label="备注（可选）">
          <el-input v-model="form.note" maxlength="200" placeholder="如：周三分组讨论用" style="max-width: 420px" />
        </el-form-item>
        <el-form-item label="选择成员（来自本课在选学生）">
          <el-checkbox-group v-model="form.ids">
            <el-checkbox v-for="s in students" :key="s.student_id" :value="s.student_id" :label="s.student_id">
              {{ s.student_no }} {{ s.name }}
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="create">创建分组</el-button>
          <span class="jw-muted" style="margin-left: 10px">已选 {{ form.ids.length }} 人</span>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never">
      <template #header>已有分组（{{ groups.length }}）</template>
      <el-empty v-if="groups.length === 0" description="还没有分组，先建一个再发作业" />
      <div v-for="g in groups" :key="g.id" class="group-row">
        <div class="group-head">
          <b>{{ g.name }}</b>
          <el-tag size="small" type="success" effect="plain">{{ g.member_count }} 人</el-tag>
          <span v-if="g.note" class="jw-muted">{{ g.note }}</span>
        </div>
        <div class="members">
          <el-tag v-for="m in g.members" :key="m.student_id" size="small" effect="plain" style="margin: 2px">
            {{ m.student_no }} {{ m.name }}
          </el-tag>
        </div>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.group-row {
  padding: 10px 0;
  border-bottom: 1px dashed #eef1f6;
}
.group-row:last-child {
  border-bottom: none;
}
.group-head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  margin-bottom: 6px;
}
.members {
  display: flex;
  flex-wrap: wrap;
}
</style>