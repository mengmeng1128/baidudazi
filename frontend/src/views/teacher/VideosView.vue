<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { courseApi } from '@/api/course'
import { uploadApi } from '@/api/teaching'
import { videoApi, type VideoItem } from '@/api/video'
import TeacherPageHead from '@/components/TeacherPageHead.vue'

const route = useRoute()
const courseId = Number(route.params.id)
const courseName = ref('')
const videos = ref<VideoItem[]>([])
const videoTitle = ref('')
const uploading = ref(false)
const loading = ref(false)
const preview = ref<VideoItem | null>(null)
const previewVisible = ref(false)

async function load() {
  loading.value = true
  try {
    const [detail, list] = await Promise.all([courseApi.detail(courseId), videoApi.list(courseId)])
    courseName.value = detail.data.name
    videos.value = list.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function uploadVideo(options: { file: File }) {
  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', options.file)
    const up = await uploadApi.image(fd)
    const title = videoTitle.value.trim() || options.file.name.replace(/\.[^.]+$/, '').slice(0, 128)
    await videoApi.create(courseId, {
      title,
      url: up.data.url,
      size_bytes: up.data.size,
      content_type: up.data.content_type,
    })
    ElMessage.success('视频已上传并登记，学生端「课程视频」能看到')
    videoTitle.value = ''
    videos.value = (await videoApi.list(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    uploading.value = false
  }
}

function openPreview(v: VideoItem) {
  preview.value = v
  previewVisible.value = true
}

function fmtSize(v: VideoItem) {
  return v.size_mb ? `${v.size_mb.toFixed(2)} MB` : '—'
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <TeacherPageHead
      :title="`课程视频 · ${courseName || '本课程'}`"
      desc="上传讲解回放与操作演示（MP4 / WEBM，单个 ≤ 50MB），学生端「课程视频」可直接播放。"
      :back="`/teacher/courses/${courseId}`"
      tag="教师端"
    />

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>上传视频</template>
      <div class="upload-row">
        <el-input v-model="videoTitle" maxlength="128" placeholder="视频标题，留空则用文件名" style="flex: 1" />
        <el-upload
          :show-file-list="false"
          accept="video/mp4,video/webm"
          :http-request="uploadVideo"
          :disabled="uploading"
        >
          <el-button type="primary" :loading="uploading">选择视频并上传</el-button>
        </el-upload>
      </div>
    </el-card>

    <el-card shadow="never">
      <template #header>本课程视频（{{ videos.length }}）</template>
      <el-empty v-if="videos.length === 0" description="这门课还没有上传视频" />
      <div v-for="v in videos" :key="v.id" class="video-row">
        <div class="video-info">
          <b>{{ v.title }}</b>
          <span class="jw-muted">{{ fmtSize(v) }} · {{ v.created_at }} · {{ v.author_name }}</span>
        </div>
        <el-button link type="primary" @click="openPreview(v)">预览</el-button>
      </div>
    </el-card>

    <el-dialog v-model="previewVisible" :title="preview?.title ?? ''" width="720px" destroy-on-close>
      <video v-if="preview" :src="preview.url" controls style="width: 100%; border-radius: 8px" />
    </el-dialog>
  </div>
</template>

<style scoped>
.upload-row {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}
.video-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px dashed #eef1f6;
}
.video-row:last-child {
  border-bottom: none;
}
.video-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
</style>