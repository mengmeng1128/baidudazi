<script setup lang="ts">
/** 学生端「课程资料」：按已选课查看老师登记的课件/教案/试卷，点开在网盘下载。 */
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { enrollApi, type EnrollmentItem } from '@/api/course'
import { KIND_LABEL, resourceApi, type ResourceItem } from '@/api/resource'

const router = useRouter()
const courses = ref<EnrollmentItem[]>([])
const courseId = ref<number | null>(null)
const items = ref<ResourceItem[]>([])
const loading = ref(false)

async function loadCourses() {
  try {
    const res = await enrollApi.my()
    courses.value = res.data.filter((c) => c.status === 'selected')
    if (!courseId.value && courses.value.length) {
      courseId.value = courses.value[0].course_id
      await loadItems()
    }
  } catch {
    /* 拦截器已提示 */
  }
}

async function loadItems() {
  if (!courseId.value) return
  loading.value = true
  try {
    items.value = (await resourceApi.list(courseId.value)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function open(item: ResourceItem) {
  // 直接打开老师登记的下载地址（已换成国内可访问的镜像），大文件不走站内中转
  window.open(item.url, '_blank', 'noopener')
}

onMounted(loadCourses)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap">
        <div style="flex: 1; min-width: 200px">
          <h2 style="margin: 0 0 6px; font-size: 20px">课程资料</h2>
          <p class="jw-muted" style="margin: 0; font-size: 13px">
            课件、教案、试卷由本站中转下载（后端代取文件再传给你），大文件请等几秒后另存。
          </p>
        </div>
        <el-select v-model="courseId" placeholder="选择课程" style="width: 200px" @change="loadItems">
          <el-option
            v-for="c in courses"
            :key="c.course_id"
            :label="`${c.name}（${c.teacher_name}）`"
            :value="c.course_id"
          />
        </el-select>
      </div>
      <el-empty
        v-if="courses.length === 0"
        description="还没有选课，选一门课，这里就会出现课件和试卷"
        :image-size="72"
      >
        <el-button type="primary" @click="router.push('/student/courses')">去选课</el-button>
      </el-empty>
    </el-card>

    <template v-if="courseId">
      <el-card v-for="item in items" :key="item.id" shadow="never" style="margin-bottom: 10px">
        <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap">
          <el-tag size="small" effect="plain">{{ KIND_LABEL[item.kind] || item.kind }}</el-tag>
          <strong style="flex: 1; min-width: 160px">{{ item.title }}</strong>
          <span class="jw-muted" style="font-size: 12px">{{ item.author_name }} · {{ item.created_at }}</span>
          <el-button type="primary" size="small" @click="open(item)">下载文件</el-button>
        </div>
        <p v-if="item.description" class="jw-muted" style="margin: 8px 0 0; font-size: 13px">
          {{ item.description }}
        </p>
        <p class="jw-muted" style="margin: 6px 0 0; font-size: 12px; word-break: break-all">{{ item.url }}</p>
      </el-card>
      <el-empty
        v-if="items.length === 0"
        description="这门课的资料老师还没上传，可以先问问助教怎么预习"
        :image-size="72"
      >
        <el-button @click="router.push('/student/assistant')">问助教</el-button>
      </el-empty>
    </template>
  </div>
</template>