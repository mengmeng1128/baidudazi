<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { courseApi } from '@/api/course'
import { prestudyApi, type Prestudy } from '@/api/prestudy'
import TeacherPageHead from '@/components/TeacherPageHead.vue'

const route = useRoute()
const courseId = Number(route.params.id)
const courseName = ref('')
const prestudies = ref<Prestudy[]>([])
const loading = ref(false)
const saving = ref(false)
const form = reactive({ title: '', content: '', resource_url: '', deadline: '' })

async function load() {
  loading.value = true
  try {
    const [detail, pres] = await Promise.all([courseApi.detail(courseId), prestudyApi.byCourse(courseId)])
    courseName.value = detail.data.name
    prestudies.value = pres.data
  } catch {
    /* 拦截器已提示 */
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
  const size = p.class_size || 0
  if (!size) return 0
  return Math.min(100, Math.round(((p.read_count || 0) / size) * 100))
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <TeacherPageHead
      :title="`课前预习 · ${courseName || '本课程'}`"
      desc="发布预习任务，学生在「课前预习」里标记已读；这里能看到已读人数与完成比例。"
      :back="`/teacher/courses/${courseId}`"
    />

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>发布预习（已发布 {{ prestudies.length }} 条）</template>
      <el-form label-position="top">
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
    </el-card>

    <el-card shadow="never">
      <template #header>已发布</template>
      <el-empty v-if="prestudies.length === 0" description="还没发布预习任务" />
      <div v-for="p in prestudies" :key="p.id" class="pre-item">
        <div class="pre-head">
          <b>{{ p.title }}</b>
          <span class="jw-muted">{{ p.created_at }}</span>
        </div>
        <p class="jw-muted pre-body">{{ p.content }}</p>
        <p v-if="p.deadline" class="jw-muted">建议 {{ p.deadline }} 前完成</p>
        <div class="pre-progress">
          <el-progress :percentage="rate(p)" :stroke-width="8" style="flex: 1" />
          <span class="jw-muted">已读 {{ p.read_count }}/{{ p.class_size }}</span>
        </div>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.pre-item {
  padding: 12px 0;
  border-bottom: 1px dashed #eef1f6;
}
.pre-item:last-child {
  border-bottom: none;
}
.pre-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  font-size: 15px;
}
.pre-body {
  margin: 6px 0;
}
.pre-progress {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 6px;
}
</style>