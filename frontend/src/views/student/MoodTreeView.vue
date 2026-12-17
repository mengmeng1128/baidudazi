<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { enrollApi, type EnrollmentItem } from '@/api/course'
import { BRANCHES, MOODS, moodApi, positionOf, type Whisper } from '@/api/mood'

const myCourses = ref<EnrollmentItem[]>([])
const courseId = ref<number | null>(null)
const whispers = ref<Whisper[]>([])
const loading = ref(false)
const busy = ref(false)
const ry = ref(0)
const active = ref<Whisper | null>(null)
const dialogVisible = ref(false)

const form = reactive({ mood: 'calm', branch: 'leaf', slot: 0, content: '' })

const treeWhispers = computed(() => whispers.value.filter((w) => w.course_id === courseId.value))
const pendingCount = computed(() => treeWhispers.value.filter((w) => w.status === 'pending').length)

function moodMeta(id: string) {
  return MOODS.find((m) => m.id === id) ?? MOODS[0]
}

function statusClass(w: Whisper): string {
  if (w.status === 'pending') return 'is-pending'
  if (w.status === 'rejected') return 'is-rejected'
  return 'is-approved'
}

function leafStyle(w: Whisper) {
  const pos = positionOf(w.branch, w.slot)
  return { left: `${pos.x}%`, top: `${pos.y}%` }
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
  dialogVisible.value = true
}

function rotate(step: number) {
  ry.value = Math.max(-38, Math.min(38, ry.value + step))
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
            把心事埋在树上，树洞会先回你一句；管理员审核后，老师才看得到，也可选择介入。可以先转一圈看看你的树。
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
      <el-card shadow="never" style="margin-bottom: 12px">
        <div class="scene">
          <div class="tree" :style="{ '--ry': `${ry}deg` }">
            <div class="glow" />
            <div class="trunk" />
            <div class="canopy canopy--back" />
            <div class="canopy canopy--mid" />
            <div class="canopy canopy--top" />
            <button
              v-for="w in treeWhispers"
              :key="w.id"
              type="button"
              class="leaf"
              :class="statusClass(w)"
              :style="leafStyle(w)"
              :title="`${moodMeta(w.mood).label} · ${w.status === 'approved' ? '已通过审核' : w.status === 'pending' ? '等待审核' : '已驳回'}`"
              @click="open(w)"
            >
              {{ moodMeta(w.mood).emoji }}
            </button>
          </div>
        </div>
        <div class="rotate">
          <el-button size="small" @click="rotate(-15)">向左转</el-button>
          <span class="jw-muted" style="font-size: 12px">当前 {{ ry }}°（可左右转动看树）</span>
          <el-button size="small" @click="rotate(15)">向右转</el-button>
          <el-button size="small" @click="rotate(0 - ry)">正面</el-button>
        </div>
        <p class="jw-muted" style="margin: 10px 0 0; font-size: 12px">
          树上共有 {{ treeWhispers.length }} 条心事，其中 {{ pendingCount }} 条在等管理员审核；点叶子可以看树洞的回话。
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

.scene {
  perspective: 1000px;
  height: 430px;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  overflow: hidden;
}

.tree {
  position: relative;
  width: 280px;
  height: 400px;
  transform-style: preserve-3d;
  transform: rotateX(-6deg) rotateY(var(--ry, 0deg));
  transition: transform 0.45s ease;
}

.glow {
  position: absolute;
  left: 50%;
  bottom: 40px;
  width: 320px;
  height: 320px;
  margin-left: -160px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 236, 190, 0.55), rgba(255, 236, 190, 0) 70%);
  transform: translateZ(-80px);
}

.trunk {
  position: absolute;
  left: 50%;
  bottom: 0;
  width: 38px;
  height: 165px;
  margin-left: -19px;
  border-radius: 10px 10px 4px 4px;
  background: linear-gradient(90deg, #7a4c2a, #a9713f 45%, #8a5a34);
  box-shadow: inset -6px 0 8px rgba(0, 0, 0, 0.18);
  transform: translateZ(0);
}

.canopy {
  position: absolute;
  left: 50%;
  border-radius: 50%;
  filter: blur(0.4px);
  box-shadow: inset -18px -12px 30px rgba(0, 0, 0, 0.18), 0 10px 22px rgba(63, 125, 58, 0.18);
}

.canopy--back {
  width: 230px;
  height: 158px;
  margin-left: -115px;
  bottom: 132px;
  background: radial-gradient(circle at 32% 28%, #6fb457, #346b31);
  transform: translateZ(-40px);
}

.canopy--mid {
  width: 196px;
  height: 140px;
  margin-left: -98px;
  bottom: 158px;
  background: radial-gradient(circle at 36% 26%, #86c468, #3f7d3a);
  transform: translateZ(18px);
}

.canopy--top {
  width: 150px;
  height: 118px;
  margin-left: -75px;
  bottom: 258px;
  background: radial-gradient(circle at 38% 26%, #98d077, #4b8b41);
  transform: translateZ(2px);
}

.leaf {
  position: absolute;
  width: 30px;
  height: 24px;
  margin: -12px 0 0 -15px;
  border-radius: 50% 50% 50% 0;
  transform: rotate(-28deg);
  border: 1.5px solid rgba(0, 0, 0, 0.12);
  background: #ffe9a8;
  box-shadow: 0 3px 8px rgba(0, 0, 0, 0.14);
  cursor: pointer;
  font-size: 12px;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  transform-style: preserve-3d;
}

.leaf:hover {
  transform: rotate(-28deg) scale(1.18);
  z-index: 5;
}

.leaf.is-approved {
  background: linear-gradient(135deg, #ffe9a8, #ffd25e);
}

.leaf.is-pending {
  background: rgba(255, 255, 255, 0.72);
  border-style: dashed;
  border-color: #b08a4e;
}

.leaf.is-rejected {
  background: #d9d4cc;
  opacity: 0.8;
}

.rotate {
  display: flex;
  gap: 10px;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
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

  .scene {
    height: 360px;
  }
}
</style>