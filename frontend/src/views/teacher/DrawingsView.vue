<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import { courseApi, type Course } from '@/api/course'
import { drawingApi, renderStrokes, type DrawingItem } from '@/api/drawing'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.id)

const course = ref<Course | null>(null)
const works = ref<DrawingItem[]>([])
const loading = ref(false)
const busy = ref(false)
const draft = reactive<Record<number, string>>({})

const cards = computed(() =>
  works.value.map((w) => ({ ...w, rendered: renderStrokes(w.strokes) })),
)
const pending = computed(() => works.value.filter((w) => !w.is_reviewed))

async function load() {
  loading.value = true
  try {
    const [detail, list] = await Promise.all([courseApi.detail(courseId), drawingApi.list(courseId)])
    course.value = detail.data
    works.value = list.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function submitReview(w: DrawingItem) {
  const text = (draft[w.id] ?? '').trim()
  if (!text) {
    ElMessage.warning('先写评语')
    return
  }
  busy.value = true
  try {
    await drawingApi.review(w.id, text)
    draft[w.id] = ''
    ElMessage.success('评语已保存，学生端可见')
    works.value = (await drawingApi.list(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <TeacherPageHead
      :title="course ? `${course.name} · 在线评图` : '在线评图'"
      desc="学生在线画的作品会汇总到这里，点开可直接写评语，学生端立刻能看到。"
      :back="`/teacher/courses/${courseId}`"
    />

    <el-card shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 18px">学生画作</h2>
      <p class="jw-muted" style="margin: 0">
        共 {{ works.length }} 份，待评 {{ pending.length }} 份；点学生图可看笔画细节，评语保存后学生端立即可见。
      </p>
    </el-card>

    <div class="grid">
      <el-card v-for="w in cards" :key="w.id" shadow="never">
        <template #header>
          <div class="cardhead">
            <strong>{{ w.title }}</strong>
            <el-tag size="small" :type="w.is_reviewed ? 'success' : 'warning'" effect="plain">
              {{ w.is_reviewed ? '已评图' : '待评图' }}
            </el-tag>
          </div>
        </template>
        <svg viewBox="0 0 800 480" class="work__svg" aria-hidden="true">
          <rect x="0" y="0" width="800" height="480" fill="#ffffff" />
          <polyline
            v-for="(s, i) in w.rendered"
            :key="i"
            :points="s.points"
            :stroke="s.c"
            :stroke-width="s.w"
            fill="none"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        <p class="jw-muted" style="margin: 8px 0 0; font-size: 12px">
          {{ w.student_name }}（{{ w.student_no }}）· {{ w.created_at }}
        </p>
        <div v-if="w.review" class="review">
          <strong>评语：</strong>{{ w.review }}
          <span class="jw-muted"> · {{ w.reviewed_at }}</span>
        </div>
        <div class="composer">
          <el-input
            v-model="draft[w.id]"
            maxlength="1000"
            :placeholder="w.is_reviewed ? '重新评语（保存后覆盖）' : '写点具体建议，比如：坐标系要标注'"
            @keyup.enter="submitReview(w)"
          />
          <el-button size="small" type="primary" :loading="busy" @click="submitReview(w)">
            {{ w.is_reviewed ? '更新评语' : '保存评语' }}
          </el-button>
        </div>
      </el-card>
    </div>

    <el-card v-if="!loading && works.length === 0" shadow="never">
      <el-empty description="还没有学生交画作" />
    </el-card>
  </div>
</template>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.cardhead {
  display: flex;
  gap: 8px;
  align-items: center;
}

.work__svg {
  width: 100%;
  height: auto;
  aspect-ratio: 800 / 480;
  border: 1px solid var(--jw-border);
  border-radius: 8px;
  background: #fff;
  display: block;
}

.review {
  margin-top: 8px;
  padding: 8px 10px;
  background: #f4f8f2;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.6;
}

.composer {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

@media (max-width: 720px) {
  .grid {
    grid-template-columns: 1fr;
  }

  .composer {
    flex-direction: column;
  }
}
</style>