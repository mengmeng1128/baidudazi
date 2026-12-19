<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import { courseApi, type Course } from '@/api/course'
import { MOODS, moodApi, type Whisper } from '@/api/mood'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.id)

const course = ref<Course | null>(null)
const whispers = ref<Whisper[]>([])
const loading = ref(false)
const busy = ref(false)
const draft = reactive<Record<number, string>>({})

const repliedCount = computed(() => whispers.value.filter((w) => w.teacher_reply).length)

function moodMeta(id: string) {
  return MOODS.find((m) => m.id === id) ?? MOODS[0]
}

async function load() {
  loading.value = true
  try {
    const [detail, list] = await Promise.all([courseApi.detail(courseId), moodApi.byCourse(courseId)])
    course.value = detail.data
    whispers.value = list.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function reply(w: Whisper) {
  const text = (draft[w.id] ?? '').trim()
  if (text.length < 2) {
    ElMessage.warning('写两句再发吧')
    return
  }
  busy.value = true
  try {
    await moodApi.teacherReply(w.id, text)
    draft[w.id] = ''
    ElMessage.success('已回复，这位同学下次打开树洞能看到')
    whispers.value = (await moodApi.byCourse(courseId)).data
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
      :title="course ? `${course.name} · 情绪树洞` : '情绪树洞'"
      desc="这里装着学生匿名埋下的心事。能出现在这儿，说明它已经过审核、被允许被看见；你若想回应，学生看得到你的话。"
      :back="`/teacher/courses/${courseId}`"
    />

    <el-card shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 18px">班级树洞</h2>
      <p class="jw-muted" style="margin: 0">
        只显示管理员审核通过的心事（匿名，不显示学生姓名）；共 {{ whispers.length }} 条，你已回复 {{ repliedCount }} 条。
        回应是自愿的，不确定怎么回可以先只写一句「看到了，需要的话课后找我」。
      </p>
    </el-card>

    <el-card v-for="w in whispers" :key="w.id" shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <span class="mood">{{ moodMeta(w.mood).emoji }} {{ moodMeta(w.mood).label }}</span>
        <el-tag size="small" :type="w.teacher_reply ? 'success' : 'info'" effect="plain">
          {{ w.teacher_reply ? '已介入' : '未介入' }}
        </el-tag>
        <span class="jw-muted" style="font-size: 12px; margin-left: auto">{{ w.created_at }}</span>
      </div>
      <p class="content">{{ w.content }}</p>
      <p v-if="w.ai_reply" class="ai"><strong>树洞 AI：</strong>{{ w.ai_reply }}</p>
      <div v-if="w.teacher_reply" class="mine">
        <strong>你的回应：</strong>{{ w.teacher_reply }}
      </div>
      <div class="composer">
        <el-input
          v-model="draft[w.id]"
          maxlength="500"
          :placeholder="w.teacher_reply ? '更新你的回应（覆盖原回复）' : '写一句回应，学生看得到，会显示你的名字'"
          @keyup.enter="reply(w)"
        />
        <el-button size="small" type="primary" :loading="busy" @click="reply(w)">
          {{ w.teacher_reply ? '更新回应' : '回应' }}
        </el-button>
      </div>
    </el-card>

    <el-card v-if="!loading && whispers.length === 0" shadow="never">
      <el-empty description="暂时没有审核通过的心事" />
    </el-card>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  gap: 8px;
  align-items: center;
}

.mood {
  font-size: 14px;
}

.content {
  margin: 8px 0 0;
  font-size: 15px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

.ai {
  margin: 10px 0 0;
  padding: 10px 12px;
  background: #f3f8f0;
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.7;
}

.mine {
  margin: 10px 0 0;
  padding: 10px 12px;
  background: #fff4ec;
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.7;
}

.composer {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

@media (max-width: 480px) {
  .composer {
    flex-direction: column;
  }
}
</style>