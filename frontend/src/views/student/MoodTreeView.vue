<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { enrollApi, type EnrollmentItem } from '@/api/course'
import { BRANCHES, MOODS, moodApi, type Whisper } from '@/api/mood'
import MoodTree3D from '@/components/MoodTree3D.vue'

const myCourses = ref<EnrollmentItem[]>([])
const courseId = ref<number | null>(null)
const whispers = ref<Whisper[]>([])
const loading = ref(false)
const busy = ref(false)
const active = ref<Whisper | null>(null)
const dialogVisible = ref(false)
const resolving = ref(false)
const starColor = ref('#FFD86B')
const treeRef = ref<InstanceType<typeof MoodTree3D> | null>(null)

// 调试/自动化入口：返回天上每颗星的屏幕坐标，供脚本点星与截图核对
onMounted(() => {
  ;(window as unknown as Record<string, unknown>).__moodStars = () => treeRef.value?.starScreenPoints?.() ?? []
})

/** 预设 10 色 + 取色器，任你给自己的那颗星选颜色 */
const STARS = [
  '#FFD86B',
  '#FFB870',
  '#FF9EB5',
  '#FF7A7A',
  '#C5A3FF',
  '#7FB3FF',
  '#8FD3FF',
  '#9FE7C6',
  '#B7FF9E',
  '#FFFFFF',
]

const form = reactive({ mood: 'calm', branch: 'leaf', slot: 0, content: '' })

const treeWhispers = computed(() => whispers.value.filter((w) => w.course_id === courseId.value))
const pendingCount = computed(() => treeWhispers.value.filter((w) => w.status === 'pending').length)
const resolvedCount = computed(() => treeWhispers.value.filter((w) => w.is_resolved).length)

function moodMeta(id: string) {
  return MOODS.find((m) => m.id === id) ?? MOODS[0]
}

async function loadCourses() {
  try {
    const res = await enrollApi.my()
    myCourses.value = res.data.filter((c) => c.status === 'selected')
    if (!courseId.value && myCourses.value.length) {
      courseId.value = myCourses.value[0].course_id
      await loadWhispers()
    }
  } catch {
    /* 拦截器已提示 */
  }
}

async function loadWhispers() {
  loading.value = true
  try {
    whispers.value = (await moodApi.my()).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function plant() {
  if (!courseId.value) return
  const text = form.content.trim()
  if (text.length < 4) {
    ElMessage.warning('多写几个字吧，至少 4 个字')
    return
  }
  busy.value = true
  try {
    const res = await moodApi.create({
      course_id: courseId.value,
      content: text,
      branch: form.branch,
      slot: form.slot,
      mood: form.mood,
    })
    form.content = ''
    form.slot = (form.slot + 1) % 8
    ElMessage.success(
      res.data.ai_degraded
        ? '已经把心事挂上树了，树洞先回你一句（演示模板）'
        : '已经把心事挂上树了，树洞回你了',
    )
    await loadWhispers()
    dialogVisible.value = true
    active.value = res.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

function open(w: Whisper) {
  active.value = w
  starColor.value = w.star_color || '#FFD86B'
  dialogVisible.value = true
}

function openById(id: number) {
  const w = whispers.value.find((x) => x.id === id)
  if (w) open(w)
}

async function applyStar(successText: string) {
  if (!active.value) return
  resolving.value = true
  try {
    const { data } = await moodApi.resolve(active.value.id, { color: starColor.value })
    active.value = data
    const i = whispers.value.findIndex((w) => w.id === data.id)
    if (i >= 0) whispers.value[i] = data
    ElMessage.success(successText)
    dialogVisible.value = false
  } catch {
    /* 拦截器已提示 */
  } finally {
    resolving.value = false
  }
}

function resolveActive() {
  return applyStar('它升到天上了，变成一颗属于你的星星')
}

function recolorActive() {
  return applyStar('星星换好颜色了')
}

onMounted(async () => {
  await loadCourses()
  await loadWhispers()
})
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div style="flex: 1; min-width: 0">
          <h2 style="margin: 0 0 6px; font-size: 20px">情绪树洞</h2>
          <p class="jw-muted" style="margin: 0">
            把心事埋在树上，树洞会先回你一句；管理员审核后，老师才看得到，也可选择介入。心事想通了，就让它升到天上变成一颗星。
          </p>
        </div>
        <el-select v-model="courseId" placeholder="选择课程" style="width: 200px" @change="loadWhispers">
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
      <el-card shadow="never" style="margin-bottom: 12px; padding-bottom: 4px">
        <MoodTree3D ref="treeRef" :whispers="treeWhispers" @open="openById" />
        <p class="jw-muted" style="margin: 10px 0 0; font-size: 12px">
          树上挂着 {{ treeWhispers.length - resolvedCount }} 条还没放下的心事（{{ pendingCount }} 条等审核），天上已经有
          {{ resolvedCount }} 颗星。拖动可以 360° 转着看，点光球或星星都能打开它。
        </p>
      </el-card>

      <el-card shadow="never" style="margin-bottom: 12px">
        <template #header>埋一个心事</template>
        <div class="moods">
          <button
            v-for="m in MOODS"
            :key="m.id"
            type="button"
            class="mood"
            :class="{ 'is-active': form.mood === m.id }"
            @click="form.mood = m.id"
          >
            <span>{{ m.emoji }}</span>
            <span>{{ m.label }}</span>
          </button>
        </div>
        <div class="branches">
          <button
            v-for="b in BRANCHES"
            :key="b.id"
            type="button"
            class="branch"
            :class="{ 'is-active': form.branch === b.id }"
            @click="form.branch = b.id"
          >
            <strong>{{ b.label }}</strong>
            <span class="jw-muted">{{ b.desc }}</span>
          </button>
        </div>
        <el-input
          v-model="form.content"
          type="textarea"
          :rows="3"
          maxlength="500"
          show-word-limit
          placeholder="写下来会轻松一点。这里只有你和树洞、以及审核后的老师能看到。"
        />
        <div class="plant">
          <el-button type="primary" :loading="busy" @click="plant">埋到树上</el-button>
        </div>
      </el-card>

      <el-card shadow="never">
        <template #header>我的心事（{{ whispers.length }}）</template>
        <div v-for="w in whispers" :key="w.id" class="row" @click="open(w)">
          <div class="row__head">
            <el-tag size="small" effect="plain">{{ w.course_name }}</el-tag>
            <span>{{ moodMeta(w.mood).emoji }} {{ moodMeta(w.mood).label }}</span>
            <el-tag
              size="small"
              :type="w.status === 'approved' ? 'success' : w.status === 'rejected' ? 'danger' : 'warning'"
              effect="plain"
            >
              {{ w.status === 'approved' ? '已通过审核' : w.status === 'rejected' ? '已驳回' : '待审核' }}
            </el-tag>
            <el-tag v-if="w.is_resolved" size="small" effect="dark" type="info">
              ★ 已变成星星
            </el-tag>
            <span class="jw-muted" style="font-size: 12px; margin-left: auto">{{ w.created_at }}</span>
          </div>
          <p class="row__content">{{ w.content }}</p>
          <p v-if="w.ai_reply" class="row__ai"><strong>树洞：</strong>{{ w.ai_reply }}</p>
          <p v-if="w.teacher_reply" class="row__teacher">
            <strong>{{ w.teacher_name || '老师' }}：</strong>{{ w.teacher_reply }}
          </p>
        </div>
        <el-empty v-if="whispers.length === 0" description="还没埋过心事" :image-size="64" />
      </el-card>
    </template>

    <el-dialog v-model="dialogVisible" :title="active ? moodMeta(active.mood).label + ' 的心事' : '心事'" width="520px">
      <template v-if="active">
        <p class="dialog__content">{{ active.content }}</p>
        <div v-if="active.ai_reply" class="dialog__ai">
          <strong>树洞回你：</strong>{{ active.ai_reply }}
          <p v-if="active.ai_degraded" class="jw-muted" style="font-size: 12px; margin: 6px 0 0">
            当前为演示模板回应，配置模型 Key 后会换成 AI 生成的回复。
          </p>
        </div>
        <div v-if="active.teacher_reply" class="dialog__teacher">
          <strong>{{ active.teacher_name || '老师' }} 的回应：</strong>{{ active.teacher_reply }}
        </div>

        <div v-if="!active.is_resolved" class="resolve-box">
          <p class="resolve-box__title">如果这件事你已经想通了，可以让它升到天上，变成一颗星。</p>
          <div class="swatches">
            <button
              v-for="c in STARS"
              :key="c"
              type="button"
              class="swatch"
              :class="{ 'is-active': starColor.toLowerCase() === c.toLowerCase() }"
              :style="{ background: c }"
              :title="c"
              @click="starColor = c"
            />
            <el-color-picker v-model="starColor" size="small" />
          </div>
          <el-button type="primary" :loading="resolving" @click="resolveActive">我放下了，让它变成星星</el-button>
        </div>

        <div v-else class="resolved-box">
          <p class="resolved-box__title">
            <span class="star-mark" :style="{ color: active.star_color || '#FFD86B' }">★</span>
            它已经挂在天上了，颜色是 {{ active.star_color }}（{{ active.resolved_at }}）
          </p>
          <div class="swatches">
            <button
              v-for="c in STARS"
              :key="c"
              type="button"
              class="swatch"
              :class="{ 'is-active': starColor.toLowerCase() === c.toLowerCase() }"
              :style="{ background: c }"
              :title="c"
              @click="starColor = c"
            />
            <el-color-picker v-model="starColor" size="small" />
            <el-button size="small" :loading="resolving" @click="recolorActive">换个颜色</el-button>
          </div>
        </div>

        <p class="jw-muted" style="font-size: 12px; margin-top: 10px">
          状态：{{ active.status === 'approved' ? '已通过审核（老师可见）' : active.status === 'rejected' ? `已驳回：${active.reject_reason}` : '等待管理员审核' }}
          · {{ active.created_at }}
        </p>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  gap: 12px;
  align-items: center;
}

.moods {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.mood {
  display: flex;
  gap: 6px;
  align-items: center;
  padding: 6px 12px;
  border: 1.5px solid var(--jw-border);
  border-radius: 999px;
  background: #fffdfa;
  cursor: pointer;
  font-size: 13px;
}

.mood.is-active {
  border-color: #c96a3d;
  background: #fff4ec;
}

.branches {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 10px;
}

.branch {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 10px;
  border: 1.5px solid var(--jw-border);
  border-radius: 10px;
  background: #fffdfa;
  cursor: pointer;
  text-align: left;
  font-size: 13px;
}

.branch.is-active {
  border-color: #3f7d3a;
  background: #f3f8f0;
}

.plant {
  margin-top: 10px;
  text-align: right;
}

.row {
  padding: 10px 0;
  border-bottom: 1px dashed var(--jw-border);
  cursor: pointer;
}

.row:last-of-type {
  border-bottom: none;
}

.row__head {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
  font-size: 13px;
}

.row__content {
  margin: 6px 0 0;
  font-size: 14px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.row__ai {
  margin: 8px 0 0;
  padding: 8px 10px;
  background: #f3f8f0;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.7;
}

.row__teacher {
  margin: 8px 0 0;
  padding: 8px 10px;
  background: #fff4ec;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.7;
}

.dialog__content {
  margin: 0;
  font-size: 15px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

.dialog__ai,
.dialog__teacher {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.7;
}

.dialog__ai {
  background: #f3f8f0;
}

.dialog__teacher {
  background: #fff4ec;
}

.resolve-box {
  margin-top: 14px;
  padding: 12px;
  border: 1px dashed #9ec7e4;
  border-radius: 12px;
  background: linear-gradient(180deg, #f4f9ff, #eef6fb);
}

.resolve-box__title {
  margin: 0 0 10px;
  font-size: 13px;
  color: #2f5566;
}

.swatches {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
  margin-bottom: 10px;
}

.swatch {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 2px solid transparent;
  box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.12);
  cursor: pointer;
  transition: transform 0.15s ease;
}

.swatch:hover {
  transform: scale(1.12);
}

.swatch.is-active {
  border-color: #2f5566;
}

.resolved-box {
  margin-top: 14px;
  padding: 12px;
  border-radius: 12px;
  background: #fffbea;
  border: 1px dashed #e3c96b;
}

.resolved-box__title {
  margin: 0 0 10px;
  font-size: 13px;
  color: #6b5a1f;
}

.star-mark {
  font-size: 16px;
  margin-right: 2px;
}

@media (max-width: 480px) {
  .head {
    flex-direction: column;
    align-items: stretch;
  }

  .head :deep(.el-select) {
    width: 100% !important;
  }

  .branches {
    grid-template-columns: 1fr;
  }

  .swatch {
    width: 26px;
    height: 26px;
  }
}
</style>