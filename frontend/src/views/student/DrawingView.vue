<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { enrollApi, type EnrollmentItem } from '@/api/course'
import { drawingApi, renderStrokes, type DrawingItem } from '@/api/drawing'

type Point = [number, number]
interface Stroke {
  c: string
  w: number
  p: Point[]
}

const LOGW = 800
const LOGH = 480

// 英语等语言类课程不开放画图（与后端 DRAWING_UNSUPPORTED_COURSE_KEYWORDS 保持一致）
const DRAWING_EXCLUDED_KEYWORDS = ['英语']

const myCourses = ref<EnrollmentItem[]>([])
const courseId = ref<number | null>(null)
const works = ref<DrawingItem[]>([])
const loading = ref(false)
const busy = ref(false)
const title = ref('')
const color = ref('#c96a3d')
const brush = ref(4)
type Tool = 'pen' | 'rect' | 'circle' | 'triangle' | 'line'
const tool = ref<Tool>('pen')
const aiPrompt = ref('')
const aiBusy = ref(false)
const strokes = ref<Stroke[]>([])
const drawing = ref(false)
const canvasEl = ref<HTMLCanvasElement | null>(null)

const cards = computed(() =>
  works.value.map((w) => ({ ...w, rendered: renderStrokes(w.strokes) })),
)

async function loadCourses() {
  try {
    const res = await enrollApi.my()
    myCourses.value = res.data
      .filter((c) => c.status === 'selected')
      .filter((c) => !DRAWING_EXCLUDED_KEYWORDS.some((k) => c.name.includes(k)))
    if (!courseId.value && myCourses.value.length) {
      courseId.value = myCourses.value[0].course_id
      await loadWorks()
    }
  } catch {
    /* 拦截器已提示 */
  }
}

async function loadWorks() {
  if (!courseId.value) return
  loading.value = true
  try {
    works.value = (await drawingApi.list(courseId.value)).data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function onCourseChange() {
  strokes.value = []
  title.value = ''
  await nextTick()
  redraw()
  await loadWorks()
}

function drawStroke(ctx: CanvasRenderingContext2D, s: Stroke) {
  if (!s.p.length) return
  ctx.strokeStyle = s.c
  ctx.lineWidth = s.w
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  ctx.beginPath()
  ctx.moveTo(s.p[0][0], s.p[0][1])
  for (let i = 1; i < s.p.length; i += 1) ctx.lineTo(s.p[i][0], s.p[i][1])
  ctx.stroke()
}

function redraw() {
  const el = canvasEl.value
  if (!el) return
  const ctx = el.getContext('2d')
  if (!ctx) return
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, el.width, el.height)
  strokes.value.forEach((s) => drawStroke(ctx, s))
}

function pos(e: PointerEvent, el: HTMLCanvasElement): Point {
  const r = el.getBoundingClientRect()
  return [((e.clientX - r.left) / r.width) * el.width, ((e.clientY - r.top) / r.height) * el.height]
}

let shapeStart: Point | null = null

/** 方形/圆形/三角/直线都转成点集，沿用既有笔画格式：保存与教师端评图无需改动 */
function shapePoints(kind: Tool, a: Point, b: Point): Point[] {
  if (kind === 'line') return [a, b]
  if (kind === 'rect') {
    return [
      [a[0], a[1]],
      [b[0], a[1]],
      [b[0], b[1]],
      [a[0], b[1]],
      [a[0], a[1]],
    ]
  }
  const cx = (a[0] + b[0]) / 2
  const cy = (a[1] + b[1]) / 2
  if (kind === 'circle') {
    const rx = Math.abs(b[0] - a[0]) / 2
    const ry = Math.abs(b[1] - a[1]) / 2
    const pts: Point[] = []
    for (let i = 0; i <= 48; i += 1) {
      const t = (i / 48) * Math.PI * 2
      pts.push([cx + Math.cos(t) * rx, cy + Math.sin(t) * ry])
    }
    return pts
  }
  // 三角形：以拖拽框为外接矩形
  return [
    [cx, a[1]],
    [b[0], b[1]],
    [a[0], b[1]],
    [cx, a[1]],
  ]
}

function onDown(e: PointerEvent) {
  const el = canvasEl.value
  if (!el) return
  drawing.value = true
  const p = pos(e, el)
  if (tool.value === 'pen') {
    strokes.value.push({ c: color.value, w: brush.value, p: [p] })
  } else {
    shapeStart = p
    strokes.value.push({ c: color.value, w: brush.value, p: shapePoints(tool.value, p, p) })
  }
  redraw()
}

function onMove(e: PointerEvent) {
  if (!drawing.value) return
  const el = canvasEl.value
  if (!el) return
  const p = pos(e, el)
  if (tool.value === 'pen') {
    strokes.value[strokes.value.length - 1].p.push(p)
  } else if (shapeStart) {
    strokes.value[strokes.value.length - 1].p = shapePoints(tool.value, shapeStart, p)
  }
  redraw()
}

function onUp() {
  drawing.value = false
  shapeStart = null
}

/** 一键 AI 生成：按描述生成图案铺到画布，可继续手改后再保存 */
async function aiGenerate() {
  if (!courseId.value) return
  const prompt = aiPrompt.value.trim()
  if (prompt.length < 2) {
    ElMessage.warning('写下想画什么，例如：星空下的山、海边的城市、森林里的小屋')
    return
  }
  aiBusy.value = true
  try {
    const res = await drawingApi.aiGenerate({ prompt, course_id: courseId.value })
    strokes.value = JSON.parse(res.data.strokes) as Stroke[]
    title.value = res.data.title
    redraw()
    ElMessage.success(
      res.data.degraded ? '已按描述生成图案（算法生成，接模型 Key 后会由 AI 更细致地画）' : 'AI 已按描述画好了',
    )
  } catch {
    /* 拦截器已提示 */
  } finally {
    aiBusy.value = false
  }
}

function undo() {
  if (!strokes.value.length) return
  strokes.value.pop()
  redraw()
}

function clearAll() {
  strokes.value = []
  redraw()
}

async function save() {
  if (!courseId.value) return
  if (!strokes.value.length) {
    ElMessage.warning('先画几笔再保存')
    return
  }
  if (!title.value.trim()) {
    ElMessage.warning('给作品起个标题，老师好认')
    return
  }
  busy.value = true
  try {
    await drawingApi.save(courseId.value, {
      title: title.value.trim(),
      strokes: JSON.stringify(strokes.value),
    })
    ElMessage.success('已保存，老师可在「在线评图」看到')
    title.value = ''
    strokes.value = []
    redraw()
    await loadWorks()
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  await loadCourses()
  await nextTick()
  redraw()
})
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="head">
        <div style="flex: 1; min-width: 0">
          <h2 style="margin: 0 0 6px; font-size: 20px">在线画图</h2>
          <p class="jw-muted" style="margin: 0">
            画完保存，老师会在「在线评图」里看你的图并写评语；支持鼠标和手指画。
          </p>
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
      <el-empty v-if="myCourses.length === 0" description="暂无可画图的课程（语言类课程不开放画图）" :image-size="72" />
    </el-card>

    <el-card v-if="courseId" shadow="never" style="margin-bottom: 12px">
      <template #header>
        画板
        <span class="jw-muted" style="font-weight: 400; font-size: 13px">（{{ strokes.length }} 笔）</span>
      </template>
      <canvas
        ref="canvasEl"
        :width="LOGW"
        :height="LOGH"
        class="board"
        @pointerdown.prevent="onDown"
        @pointermove.prevent="onMove"
        @pointerup="onUp"
        @pointerleave="onUp"
      />
      <div class="tools tools--shapes">
        <el-button-group>
          <el-button size="small" :type="tool === 'pen' ? 'primary' : 'default'" @click="tool = 'pen'">画笔</el-button>
          <el-button size="small" :type="tool === 'rect' ? 'primary' : 'default'" @click="tool = 'rect'">方形</el-button>
          <el-button size="small" :type="tool === 'circle' ? 'primary' : 'default'" @click="tool = 'circle'">圆形</el-button>
          <el-button size="small" :type="tool === 'triangle' ? 'primary' : 'default'" @click="tool = 'triangle'">三角</el-button>
          <el-button size="small" :type="tool === 'line' ? 'primary' : 'default'" @click="tool = 'line'">直线</el-button>
        </el-button-group>
        <span class="jw-muted" style="font-size: 12px">形状：按住拖动即可</span>
      </div>
      <div class="tools tools--ai">
        <el-input
          v-model="aiPrompt"
          maxlength="100"
          placeholder="一键 AI 生成：描述想画的东西，例如 星空下的山 / 海边的城市 / 森林里的小屋"
          style="flex: 1; min-width: 220px"
        />
        <el-button type="success" size="small" :loading="aiBusy" @click="aiGenerate">一键 AI 生成</el-button>
      </div>
      <div class="tools">
        <el-color-picker v-model="color" size="small" />
        <span class="jw-muted" style="font-size: 12px">粗细</span>
        <el-slider v-model="brush" :min="1" :max="16" style="width: 120px" />
        <el-button size="small" @click="undo">撤销</el-button>
        <el-button size="small" @click="clearAll">清空</el-button>
        <el-input v-model="title" maxlength="64" placeholder="作品标题，例如：链表结构示意图" style="width: 220px" />
        <el-button type="primary" size="small" :loading="busy" @click="save">保存作品</el-button>
      </div>
    </el-card>

    <el-card v-if="courseId" shadow="never">
      <template #header>我的画作（{{ works.length }}）</template>
      <div class="works">
        <div v-for="w in cards" :key="w.id" class="work">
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
          <div class="work__meta">
            <strong>{{ w.title }}</strong>
            <el-tag size="small" :type="w.is_reviewed ? 'success' : 'info'" effect="plain">
              {{ w.is_reviewed ? '已评图' : '待评图' }}
            </el-tag>
          </div>
          <p class="jw-muted" style="margin: 4px 0 0; font-size: 12px">{{ w.created_at }}</p>
          <p v-if="w.review" class="work__review">
            <strong>老师评语：</strong>{{ w.review }}
            <span class="jw-muted"> · {{ w.reviewed_at }}</span>
          </p>
        </div>
      </div>
      <el-empty v-if="works.length === 0" description="还没保存过画作" :image-size="64" />
    </el-card>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  gap: 12px;
  align-items: center;
}

.board {
  width: 100%;
  max-width: 100%;
  height: auto;
  aspect-ratio: 800 / 480;
  border: 1px solid var(--jw-border);
  border-radius: 10px;
  background: #fff;
  touch-action: none;
  display: block;
}

.tools {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
  margin-top: 10px;
}

.works {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.work {
  border: 1px solid var(--jw-border);
  border-radius: 10px;
  padding: 8px;
}

.work__svg {
  width: 100%;
  height: auto;
  aspect-ratio: 800 / 480;
  border-radius: 8px;
  background: #fff;
  display: block;
}

.work__meta {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-top: 6px;
  font-size: 13px;
}

.work__review {
  margin: 8px 0 0;
  padding: 8px 10px;
  background: #f4f8f2;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.6;
}

@media (max-width: 720px) {
  .head {
    flex-direction: column;
    align-items: stretch;
  }

  .head :deep(.el-select) {
    width: 100% !important;
  }

  .works {
    grid-template-columns: 1fr;
  }

  .tools :deep(.el-input) {
    width: 100% !important;
  }
}
</style>