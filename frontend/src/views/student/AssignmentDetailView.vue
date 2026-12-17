<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { assignmentApi, uploadApi, type AssignmentItem } from '@/api/teaching'

const route = useRoute()
const router = useRouter()
const assignmentId = Number(route.params.id)

const detail = ref<AssignmentItem | null>(null)
const content = ref('')
const imageUrls = ref<string[]>([])
const loading = ref(false)
const submitting = ref(false)
const uploading = ref(false)

const overdue = computed(() => {
  if (!detail.value) return false
  const due = new Date(detail.value.deadline.replace(/-/g, '/')).getTime()
  return Date.now() > due
})

async function load() {
  loading.value = true
  try {
    const { data } = await assignmentApi.detail(assignmentId)
    detail.value = data
  } catch {
    /* 拦截器已提示；未选课会 403 */
  } finally {
    loading.value = false
  }
}

/** el-upload 自定义上传：走 /uploads，拿回相对地址 */
async function doUpload(options: { file: File }) {
  if (imageUrls.value.length >= 6) {
    ElMessage.warning('最多 6 张，先删掉一张再传')
    return
  }
  uploading.value = true
  try {
    const form = new FormData()
    form.append('file', options.file)
    const { data } = await uploadApi.image(form)
    imageUrls.value.push(data.url)
    ElMessage.success('图片已上传')
  } catch {
    /* 拦截器已提示：类型不支持 415、超过 5MB 413 */
  } finally {
    uploading.value = false
  }
}

function removeImage(index: number) {
  imageUrls.value.splice(index, 1)
}

async function submit() {
  if (!content.value.trim()) {
    ElMessage.warning('请先写下你的作答内容')
    return
  }
  submitting.value = true
  try {
    const { data } = await assignmentApi.submit(assignmentId, {
      content_text: content.value.trim(),
      image_urls: imageUrls.value,
    })
    ElMessage.success(data.is_late ? '已提交（迟交），教师批阅时会看到标记' : '提交成功')
    content.value = ''
    imageUrls.value = []
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    submitting.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-page-header content="作业详情" @back="router.push('/student/assignments')" style="margin-bottom: 12px" />

    <template v-if="detail">
      <el-card shadow="never" style="margin-bottom: 12px">
        <h2 style="margin: 0 0 6px; font-size: 20px">{{ detail.title }}</h2>
        <p class="jw-muted" style="margin: 0 0 8px">
          {{ detail.course_name }} ｜ 截止 {{ detail.deadline }}
        </p>
        <el-alert v-if="overdue" type="warning" :closable="false" show-icon
                  title="已过截止时间，现在提交仍会记录，但会标记为迟交" style="margin-bottom: 8px" />
        <div class="content">{{ detail.content }}</div>
      </el-card>

      <el-card v-if="detail.submitted" shadow="never" style="margin-bottom: 12px">
        <template #header>
          我的提交
          <el-tag v-if="detail.is_late" size="small" type="warning" style="margin-left: 8px">迟交</el-tag>
          <el-tag v-if="detail.status === 'reviewed'" size="small" type="success" style="margin-left: 8px">
            已批阅 {{ detail.score }} 分
          </el-tag>
          <el-tag v-else size="small" type="info" style="margin-left: 8px">待批阅</el-tag>
        </template>

        <el-descriptions v-if="detail.status === 'reviewed'" :column="1" border>
          <el-descriptions-item label="教师评语">{{ detail.teacher_comment || '—' }}</el-descriptions-item>
          <el-descriptions-item label="AI 鼓励反馈">{{ detail.ai_comment || '—' }}</el-descriptions-item>
        </el-descriptions>
        <p v-else class="jw-muted" style="margin: 0">已提交，等待教师批阅。下方可重新提交覆盖上一次内容。</p>

        <div v-if="detail.images?.length" class="thumbs" style="margin-top: 10px">
          <div v-for="url in detail.images" :key="url" class="thumb">
            <img :src="url" alt="提交配图" />
          </div>
        </div>
      </el-card>

      <el-card shadow="never">
        <template #header>{{ detail.submitted ? '重新提交（覆盖上一次内容与配图）' : '提交作业' }}</template>
        <el-input v-model="content" type="textarea" :rows="8" maxlength="20000" show-word-limit
                  placeholder="写下你的思路与作答内容。教师与助教都能看到这段文字。" />

        <div class="uploader">
          <el-upload :show-file-list="false" :http-request="doUpload" :disabled="uploading"
                     accept="image/png,image/jpeg,image/webp">
            <el-button :loading="uploading">上传图片</el-button>
          </el-upload>
          <span class="jw-muted" style="font-size: 13px">支持 JPG / PNG / WEBP，单张不超过 5MB，最多 6 张</span>
        </div>

        <div v-if="imageUrls.length" class="thumbs">
          <div v-for="(url, i) in imageUrls" :key="url" class="thumb">
            <img :src="url" alt="待提交配图" />
            <span class="thumb__del" title="移除" @click="removeImage(i)">×</span>
          </div>
        </div>

        <p class="jw-muted" style="margin: 8px 0 12px">
          提示：重新提交后状态会回到"待批阅"，已录入的分数需要教师重新批阅；配图会整体替换为这次选的图。
        </p>
        <el-button type="primary" :loading="submitting" @click="submit">提交</el-button>
      </el-card>
    </template>
  </div>
</template>

<style scoped>
.content {
  white-space: pre-wrap;
  line-height: 1.8;
  font-size: 15px;
}

.uploader {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin: 10px 0 4px;
}

.thumbs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 10px 0;
}

.thumb {
  position: relative;
  width: 84px;
  height: 84px;
  border: 1px solid var(--jw-border);
  border-radius: 8px;
  overflow: hidden;
  background: #faf7f2;
}

.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.thumb__del {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 18px;
  height: 18px;
  line-height: 16px;
  text-align: center;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  font-size: 13px;
  cursor: pointer;
}
</style>