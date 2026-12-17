<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { enrollApi, type EnrollmentItem } from '@/api/course'
import { videoApi, type VideoItem } from '@/api/video'

const myCourses = ref<EnrollmentItem[]>([])
const courseId = ref<number | null>(null)
const videos = ref<VideoItem[]>([])
const loading = ref(false)
const current = ref<VideoItem | null>(null)

const currentCourse = computed(() => myCourses.value.find((c) => c.course_id === courseId.value) ?? null)

async function loadCourses() {
  try {
    const res = await enrollApi.my()
    myCourses.value = res.data.filter((c) => c.status === 'selected')
    if (!courseId.value && myCourses.value.length) {
      courseId.value = myCourses.value[0].course_id
      await loadVideos()
    }
  } catch {
    /* 拦截器已提示 */
  }
}

async function loadVideos() {
  if (!courseId.value) return
  loading.value = true
  try {
    videos.value = (await videoApi.list(courseId.value)).data
    current.value = videos.value[0] ?? null
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function onCourseChange() {
  await loadVideos()
}

function play(v: VideoItem) {
  current.value = v
}

onMounted(loadCourses)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div style="flex: 1; min-width: 0">
          <h2 style="margin: 0 0 6px; font-size: 20px">课程视频</h2>
          <p class="jw-muted" style="margin: 0">老师上传的讲解回放与操作演示，随时回看。</p>
        </div>
        <el-select v-model="courseId" placeholder="选择课程" style="width: 200px" @change="onCourseChange">
          <el-option
            v-for="c in myCourses"
            :key="c.course_id"
            :label="`${c.name}（${c.teacher_name}）`"
            :value="c.course_id"
          />
        </el-select>
      </div>
      <el-empty v-if="myCourses.length === 0" description="还没有选课，先去选课中心选课" :image-size="72" />
    </el-card>

    <template v-if="courseId">
      <el-card v-if="current" shadow="never" style="margin-bottom: 12px">
        <template #header>
          <div class="playhead">
            <strong>{{ current.title }}</strong>
            <span class="jw-muted" style="font-size: 12px">
              {{ current.course_name }} · {{ current.author_name }} · {{ current.size_mb }} MB · {{ current.created_at }}
            </span>
          </div>
        </template>
        <video :key="current.id" class="player" :src="current.url" controls preload="metadata" playsinline>
          当前浏览器不支持 video 标签，请换用 Chrome / Edge。
        </video>
      </el-card>

      <el-card shadow="never">
        <template #header>本课程视频（{{ videos.length }}）</template>
        <div class="list">
          <button
            v-for="v in videos"
            :key="v.id"
            type="button"
            class="list__item"
            :class="{ 'is-active': current && current.id === v.id }"
            @click="play(v)"
          >
            <span class="list__icon">▶</span>
            <span class="list__text">
              <strong>{{ v.title }}</strong>
              <span class="jw-muted">{{ v.size_mb }} MB · {{ v.created_at }} · {{ v.author_name }}</span>
            </span>
          </button>
        </div>
        <el-empty v-if="videos.length === 0" description="这门课还没有上传视频" :image-size="64" />
      </el-card>
    </template>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  gap: 12px;
  align-items: center;
}

.playhead {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.player {
  width: 100%;
  max-height: 62vh;
  border-radius: 10px;
  background: #000;
  display: block;
}

.list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.list__item {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 10px 12px;
  border: 1.5px solid var(--jw-border);
  border-radius: 10px;
  background: #fffdfa;
  cursor: pointer;
  text-align: left;
}

.list__item.is-active {
  border-color: #c96a3d;
  background: #fff4ec;
}

.list__icon {
  color: #c96a3d;
  font-size: 14px;
}

.list__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.list__text strong {
  font-size: 14px;
}

.list__text span {
  font-size: 12px;
}

@media (max-width: 480px) {
  .head {
    flex-direction: column;
    align-items: stretch;
  }

  .head :deep(.el-select) {
    width: 100% !important;
  }
}
</style>