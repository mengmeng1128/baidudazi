<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import { assignmentApi, type AssignmentItem, type SubmissionItem } from '@/api/teaching'

const route = useRoute()
const router = useRouter()
const assignmentId = Number(route.params.id)

const assignment = ref<AssignmentItem | null>(null)
const submissions = ref<SubmissionItem[]>([])
const current = ref<SubmissionItem | null>(null)
const score = ref<number | null>(null)
const comment = ref('')
const aiComment = ref('')
const loading = ref(false)
const saving = ref(false)
const aiLoading = ref(false)

const pendingCount = computed(() => submissions.value.filter((x) => x.status !== 'reviewed').length)

async function load() {
  loading.value = true
  try {
    const [detail, list] = await Promise.all([
      assignmentApi.detail(assignmentId),
      assignmentApi.submissions(assignmentId),
    ])
    assignment.value = detail.data
    submissions.value = list.data
    if (list.data.length > 0) {
      select(list.data.find((x) => x.status !== 'reviewed') ?? list.data[0])
    }
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function select(item: SubmissionItem) {
  current.value = item
  score.value = item.score
  comment.value = item.teacher_comment ?? ''
  aiComment.value = item.ai_comment ?? ''
}

async function generateAi() {
  if (!current.value) return
  aiLoading.value = true
  try {
    const { data } = await assignmentApi.aiFeedback(current.value.submission_id)
    aiComment.value = data.ai_comment
    ElMessage.success(
      data.degraded
        ? '未配置模型，已用模板生成（可自行改写）'
        : 'AI 已生成鼓励反馈（可自行改写）',
    )
  } catch {
    /* 拦截器已提示 */
  } finally {
    aiLoading.value = false
  }
}

async function save() {
  if (!current.value) return
  if (score.value === null || score.value === undefined) {
    ElMessage.warning('请先给分（0-100）')
    return
  }
  saving.value = true
  try {
    await assignmentApi.review(current.value.submission_id, {
      score: score.value,
      teacher_comment: comment.value || null,
      ai_comment: aiComment.value || null,
    })
    ElMessage.success('已保存批阅结果')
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
      title="批阅作业"
      desc="逐份看提交与图片，写分数和评语；AI 鼓励反馈可一键生成后再自行修改。"
      back="/teacher/assignments"
    />

    <el-card v-if="assignment" shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 18px">{{ assignment.title }}</h2>
      <p class="jw-muted" style="margin: 0">
        {{ assignment.course_name }} ｜ 截止 {{ assignment.deadline }} ｜ 已交
        {{ submissions.length }} 份，待批 {{ pendingCount }} 份
      </p>
    </el-card>

    <el-row :gutter="12">
      <el-col :xs="24" :md="8">
        <el-card shadow="never">
          <template #header>提交列表</template>
          <div v-for="item in submissions" :key="item.submission_id" class="sub" :class="{ 'sub--active': current?.submission_id === item.submission_id }" @click="select(item)">
            <div class="sub__top">
              <span>{{ item.name }}</span>
              <el-tag v-if="item.status === 'reviewed'" size="small" type="success">{{ item.score }} 分</el-tag>
              <el-tag v-else size="small" type="warning">待批</el-tag>
            </div>
            <div class="jw-muted">
              {{ item.student_no }} · {{ item.class_name }}
              <span v-if="item.is_late" style="color: #c45656"> · 迟交</span>
            </div>
          </div>
          <el-empty v-if="submissions.length === 0" description="还没有学生提交" />
        </el-card>
      </el-col>

      <el-col :xs="24" :md="16">
        <el-card shadow="never">
          <template #header>
            <span v-if="current">{{ current.name }} 的提交（{{ current.submitted_at }}）</span>
            <span v-else>选择左侧学生查看内容</span>
          </template>

          <template v-if="current">
            <div class="content">{{ current.content_text }}</div>

            <el-divider />

            <el-form label-position="top">
              <el-form-item label="分数（0-100）">
                <el-input-number v-model="score" :min="0" :max="100" :step="1" style="width: 180px" />
              </el-form-item>
              <el-form-item label="教师评语">
                <el-input v-model="comment" type="textarea" :rows="3" maxlength="2000" show-word-limit
                          placeholder="写具体一点：哪里做得好、下一步怎么改" />
              </el-form-item>
              <el-form-item label="AI 鼓励反馈（可改写后保存）">
                <el-input v-model="aiComment" type="textarea" :rows="3" maxlength="2000" show-word-limit
                          placeholder="点下面按钮生成，或自己写" />
              </el-form-item>
            </el-form>

            <div style="display: flex; gap: 8px; flex-wrap: wrap">
              <el-button type="primary" :loading="saving" @click="save">保存批阅</el-button>
              <el-button :loading="aiLoading" @click="generateAi">AI 生成鼓励反馈</el-button>
            </div>
          </template>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.sub {
  padding: 8px 10px;
  border-radius: 8px;
  cursor: pointer;
  margin-bottom: 6px;
}

.sub:hover {
  background: #f7f2ea;
}

.sub--active {
  background: #f6e7dd;
}

.sub__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
  margin-bottom: 2px;
}

.content {
  white-space: pre-wrap;
  line-height: 1.8;
  font-size: 15px;
  background: #fbf8f3;
  padding: 12px;
  border-radius: 8px;
}
</style>