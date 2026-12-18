<script setup lang="ts">
/**
 * 教师端「课程资料」：把课件/教案/试卷的网盘链接登记到课程下，学生在已选课里点开。
 * 支持单条新增、批量粘贴导入（每行：标题|类型|链接|说明）。
 */
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { courseApi } from '@/api/course'
import { KIND_LABEL, RESOURCE_KINDS, resourceApi, type ResourceItem } from '@/api/resource'

const route = useRoute()
const courseId = Number(route.params.id)
const courseName = ref('')
const items = ref<ResourceItem[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const bulkVisible = ref(false)
const editing = ref<ResourceItem | null>(null)
const bulkText = ref('')

const form = reactive({ title: '', kind: 'ppt', url: '', description: '' })

const SAMPLE = `第1章 概述（PPT）|ppt|https://pan.quark.cn/s/xxxx|提取码 8x2k
计算机网络教材（PDF）|pdf|https://pan.quark.cn/s/yyyy|第8版 谢希仁
实验一 双绞线制作|doc|https://pan.quark.cn/s/zzzz|`

async function load() {
  loading.value = true
  try {
    const [detail, list] = await Promise.all([courseApi.detail(courseId), resourceApi.list(courseId)])
    courseName.value = detail.data.name
    items.value = list.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = null
  Object.assign(form, { title: '', kind: 'ppt', url: '', description: '' })
  dialogVisible.value = true
}

function openEdit(row: ResourceItem) {
  editing.value = row
  Object.assign(form, { title: row.title, kind: row.kind, url: row.url, description: row.description })
  dialogVisible.value = true
}

async function submit() {
  if (!form.title.trim()) {
    ElMessage.warning('请填标题')
    return
  }
  if (!/^https?:\/\//i.test(form.url.trim())) {
    ElMessage.warning('链接要以 http:// 或 https:// 开头')
    return
  }
  saving.value = true
  try {
    if (editing.value) {
      await resourceApi.update(editing.value.id, {
        title: form.title.trim(),
        kind: form.kind,
        url: form.url.trim(),
        description: form.description.trim(),
      })
      ElMessage.success('已更新')
    } else {
      await resourceApi.create(courseId, {
        title: form.title.trim(),
        kind: form.kind,
        url: form.url.trim(),
        description: form.description.trim(),
      })
      ElMessage.success('已登记，学生在「资料」里能看到')
    }
    dialogVisible.value = false
    items.value = (await resourceApi.list(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

function parseBulk(): { title: string; kind: string; url: string; description: string }[] {
  const out: { title: string; kind: string; url: string; description: string }[] = []
  for (const raw of bulkText.value.split('\n')) {
    const line = raw.trim()
    if (!line) continue
    const [title, kind, url, description] = line.split('|').map((s) => (s || '').trim())
    if (!title || !url) continue
    out.push({
      title,
      kind: kind && RESOURCE_KINDS.some((k) => k.value === kind) ? kind : 'link',
      url,
      description: description || '',
    })
  }
  return out
}

async function submitBulk() {
  const parsed = parseBulk()
  if (!parsed.length) {
    ElMessage.warning('没有解析到有效行，格式：标题|类型|链接|说明')
    return
  }
  if (parsed.some((p) => !/^https?:\/\//i.test(p.url))) {
    ElMessage.warning('有链接不是 http(s) 开头，先改好再导入')
    return
  }
  if (parsed.length > 50) {
    ElMessage.warning('一次最多 50 条，请分批')
    return
  }
  saving.value = true
  try {
    await resourceApi.bulk(courseId, parsed)
    ElMessage.success(`已导入 ${parsed.length} 条`)
    bulkVisible.value = false
    bulkText.value = ''
    items.value = (await resourceApi.list(courseId)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

async function remove(row: ResourceItem) {
  try {
    await ElMessageBox.confirm(`删除「${row.title}」？`, '确认删除', { type: 'warning' })
  } catch {
    return
  }
  await resourceApi.remove(row.id)
  ElMessage.success('已删除')
  items.value = (await resourceApi.list(courseId)).data
}

function download(row: ResourceItem) {
  window.open(resourceApi.downloadUrl(row.id), '_blank', 'noopener')
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap">
        <div style="flex: 1; min-width: 200px">
          <h2 style="margin: 0 0 6px; font-size: 20px">课程资料 · {{ courseName }}</h2>
          <p class="jw-muted" style="margin: 0; font-size: 13px">
            课件、教案、试卷放在网盘，这里只登记标题和链接；学生在「资料」页点开就能下载，不占系统存储。
          </p>
        </div>
        <el-button type="primary" @click="openCreate">新增资料</el-button>
        <el-button @click="bulkVisible = true">批量导入</el-button>
      </div>
    </el-card>

    <el-card shadow="never">
      <template #header>共 {{ items.length }} 条</template>
      <el-table :data="items" style="width: 100%">
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column label="类型" width="110">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ KIND_LABEL[row.kind] || row.kind }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="160" show-overflow-tooltip />
        <el-table-column prop="created_at" label="登记时间" width="160" />
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="download(row)">下载</el-button>
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!items.length" description="还没有资料，点右上「新增资料」或「批量导入」" :image-size="72" />
    </el-card>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑资料' : '新增资料'" width="560px">
      <el-form label-position="top">
        <el-form-item label="标题">
          <el-input v-model="form.title" maxlength="128" placeholder="例如 第1章 概述（PPT）" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.kind" style="width: 100%">
            <el-option v-for="k in RESOURCE_KINDS" :key="k.value" :label="k.label" :value="k.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="网盘 / 外链地址">
          <el-input v-model="form.url" maxlength="512" placeholder="https://pan.quark.cn/s/..." />
        </el-form-item>
        <el-form-item label="说明（可选）">
          <el-input v-model="form.description" maxlength="255" placeholder="例如 提取码 8x2k / 第8版 谢希仁" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="bulkVisible" title="批量导入（每行：标题|类型|链接|说明）" width="640px">
      <p class="jw-muted" style="margin: 0 0 8px; font-size: 12px">
        类型可选：ppt / pdf / doc / video / link / other，留空按 link 处理；一次最多 50 行。
      </p>
      <el-input v-model="bulkText" type="textarea" :rows="10" :placeholder="SAMPLE" />
      <template #footer>
        <el-button @click="bulkVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitBulk">导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>