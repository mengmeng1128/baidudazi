<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeacherPageHead from '@/components/TeacherPageHead.vue'
import { ElMessage } from 'element-plus'
import { courseApi, type Course, type CourseStudent } from '@/api/course'
import { prestudyApi, type Prestudy } from '@/api/prestudy'
import { uploadApi } from '@/api/teaching'
import { videoApi, type VideoItem } from '@/api/video'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.id)

const course = ref<Course | null>(null)
const students = ref<CourseStudent[]>([])
const prestudies = ref<Prestudy[]>([])
const videos = ref<VideoItem[]>([])
const videoTitle = ref('')
const videoUploading = ref(false)
const loading = ref(false)
const saving = ref(false)

const form = reactive({ title: '', content: '', resource_url: '', deadline: '' })

async function load() {
  loading.value = true
  try {
    const [detail, list, pres, vids] = await Promise.all([
      courseApi.detail(courseId),
      courseApi.students(courseId),
      prestudyApi.byCourse(courseId),
      videoApi.list(courseId),
    ])
    course.value = detail.data
    students.value = list.data
    prestudies.value = pres.data
    videos.value = vids.data
  } catch {
    /* 拦截器已提示；无权限时后端 403，前端会被带到 /403 */
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!form.title.trim() || !form.content.trim()) {
    ElMessage.warning('预习主题和要点都要填')
    return
  }
  saving.value = true
  try {
    await prestudyApi.create(courseId, {
      title: form.title.trim(),
      content: form.content.trim(),
      resource_url: form.resource_url.trim() || undefined,
      deadline: form.deadline || undefined,
    })
    ElMessage.success('已发布，学生端「课前预习」马上能看到')
    form.title = ''
    form.content = ''
    form.resource_url = ''
    form.deadline = ''
    prestudies.value = (await prestudyApi.byCourse(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

function rate(p: Prestudy): number {
  return p.class_size ? Math.round((p.read_count / p.class_size) * 100) : 0
}

/** el-upload 的 http-request：先传到 /uploads，再在课程下登记一条视频 */
async function uploadVideo(options: { file: File }) {
  videoUploading.value = true
  try {
    const form = new FormData()
    form.append('file', options.file)
    const up = await uploadApi.image(form)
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
    /* 拦截器已提示（类型或大小不合规会给出错误提示） */
  } finally {
    videoUploading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <TeacherPageHead
      title="课程详情"
      desc="预习、视频、作业、成绩与选课名单都在这一页；右上角可直达班级空间、评图与分组。"
      back="/teacher/courses"
    >
      <template #extra>
        <el-button size="small" type="primary" plain @click="router.push(`/teacher/courses/${courseId}/classroom`)">
          班级空间
        </el-button>
        <el-button size="small" plain @click="router.push(`/teacher/courses/${courseId}/drawings`)">在线评图</el-button>
        <el-button size="small" plain @click="router.push(`/teacher/courses/${courseId}/prestudy`)">预习</el-button>
        <el-button size="small" plain @click="router.push(`/teacher/courses/${courseId}/videos`)">视频</el-button>
        <el-button size="small" plain @click="router.push(`/teacher/courses/${courseId}/mood`)">班级树洞</el-button>
        <el-button
          size="small"
          plain
          @click="router.push({ path: `/teacher/courses/${courseId}/profiles`, query: { name: course?.name } })"
        >
          学生画像
        </el-button>
        <el-button
          size="small"
          plain
          @click="router.push({ path: `/teacher/courses/${courseId}/groups`, query: { name: course?.name } })"
        >
          班级分组
        </el-button>
      </template>
    </TeacherPageHead>

    <el-card v-if="course" shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 20px">
        {{ course.name }}
        <el-tag size="small" style="margin-left: 8px">{{ course.status }}</el-tag>
      </h2>
      <p class="jw-muted" style="margin: 0 0 4px">
        {{ course.code }} · {{ course.dept_name }} · {{ course.semester }} · {{ course.credit }} 学分 ·
        {{ course.hours }} 学时
      </p>
      <p class="jw-muted" style="margin: 0 0 4px">
        选课 {{ course.enrolled }}/{{ course.capacity }} ｜ {{ course.schedule_text || '上课时间待定' }}
      </p>
      <p v-if="course.reject_reason" style="margin: 8px 0 0; color: #c45656">
        驳回意见：{{ course.reject_reason }}
      </p>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        课前预习（{{ prestudies.length }}）
        <span class="jw-muted" style="font-weight: 400; font-size: 13px">
          学生端「课前预习」按课程汇总，标记已读后这里能看到完成人数
        </span>
      </template>

      <el-form label-width="92px" label-position="top">
        <el-form-item label="预习主题">
          <el-input v-model="form.title" maxlength="128" show-word-limit placeholder="例如：第 3 章 树与二叉树 · 课前预习" />
        </el-form-item>
        <el-form-item label="预习要点 / 任务">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="3"
            maxlength="5000"
            show-word-limit
            placeholder="写清楚先看哪几节、要思考什么问题；写短一点学生更容易看完"
          />
        </el-form-item>
        <el-form-item label="参考资料（可选）">
          <el-input v-model="form.resource_url" maxlength="255" placeholder="讲义 / 视频链接，可留空" />
        </el-form-item>
        <el-form-item label="建议完成时间（可选）">
          <el-date-picker
            v-model="form.deadline"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="submit">发布预习</el-button>
        </el-form-item>
      </el-form>

      <el-divider content-position="left">已发布</el-divider>
      <div v-for="p in prestudies" :key="p.id" class="pres">
        <div class="pres__main">
          <div class="pres__title">
            <strong>{{ p.title }}</strong>
            <span class="jw-muted pres__time">发布 {{ p.created_at }}</span>
          </div>
          <p class="pres__content">{{ p.content }}</p>
          <p v-if="p.deadline" class="jw-muted" style="font-size: 12px; margin: 4px 0 0">
            建议 {{ p.deadline }} 前完成
          </p>
        </div>
        <div class="pres__stat">
          <el-progress :percentage="rate(p)" :stroke-width="12" style="width: 150px" />
          <div class="jw-muted" style="font-size: 12px; margin-top: 4px; text-align: right">
            已读 {{ p.read_count }}/{{ p.class_size }}
          </div>
        </div>
      </div>
      <el-empty v-if="prestudies.length === 0" description="还没发布过预习" :image-size="72" />
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        课程视频（{{ videos.length }}）
        <span class="jw-muted" style="font-weight: 400; font-size: 13px">
          （MP4 / WEBM，单个 ≤ 50MB；学生端「课程视频」可直接播放）
        </span>
      </template>
      <div style="display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 10px">
        <el-input
          v-model="videoTitle"
          maxlength="128"
          placeholder="视频标题，留空则用文件名"
          style="flex: 1; min-width: 180px"
        />
        <el-upload
          :show-file-list="false"
          accept="video/mp4,video/webm"
          :http-request="uploadVideo"
          :disabled="videoUploading"
        >
          <el-button type="primary" :loading="videoUploading">选择视频并上传</el-button>
        </el-upload>
      </div>
      <div
        v-for="v in videos"
        :key="v.id"
        style="display: flex; gap: 12px; align-items: center; justify-content: space-between; padding: 8px 0; border-bottom: 1px dashed var(--jw-border)"
      >
        <div style="min-width: 0">
          <strong>{{ v.title }}</strong>
          <p class="jw-muted" style="margin: 4px 0 0; font-size: 12px">
            {{ v.size_mb }} MB · {{ v.created_at }} · {{ v.author_name }}
          </p>
        </div>
        <a :href="v.url" target="_blank" rel="noopener" style="font-size: 13px; white-space: nowrap">预览</a>
      </div>
      <el-empty v-if="videos.length === 0" description="还没上传视频" :image-size="64" />
    </el-card>

    <el-card shadow="never">
      <template #header>选课学生（{{ students.length }}）</template>
      <el-table :data="students" style="width: 100%">
        <el-table-column prop="student_no" label="学号" width="110" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="class_name" label="班级" min-width="110" />
        <el-table-column prop="major_name" label="专业" min-width="140" />
        <el-table-column prop="enrolled_at" label="选课时间" min-width="160" />
      </el-table>
      <el-empty v-if="students.length === 0" description="还没有学生选这门课" />
    </el-card>
  </div>
</template>

<style scoped>
.pres {
  display: flex;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px dashed var(--jw-border);
}

.pres:last-of-type {
  border-bottom: none;
}

.pres__main {
  flex: 1;
  min-width: 0;
}

.pres__title {
  display: flex;
  gap: 8px;
  align-items: baseline;
  flex-wrap: wrap;
}

.pres__time {
  font-size: 12px;
}

.pres__content {
  margin: 4px 0 0;
  font-size: 13px;
  line-height: 1.6;
  color: #4a4239;
  white-space: pre-wrap;
  word-break: break-word;
}

.pres__stat {
  flex: 0 0 auto;
}

@media (max-width: 640px) {
  .pres {
    flex-direction: column;
  }

  .pres__stat {
    align-self: stretch;
  }

  .pres__stat :deep(.el-progress),
  .pres__stat > div {
    width: 100% !important;
    text-align: left !important;
  }
}
</style>