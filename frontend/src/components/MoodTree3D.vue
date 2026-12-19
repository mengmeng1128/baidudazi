<script setup lang="ts">
/**
 * 3D 情绪树洞场景（Three.js）
 * - 低多边形圆冠树 + 草原 + 蓝天白云，可 360° 水平旋转、俯仰限位
 * - 未放下的心事是树冠上的发光球，放下后升空变成天上的星（颜色自选）
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

export interface WhisperLite {
  id: number
  branch: string
  slot: number
  mood: string
  is_resolved: boolean
  star_color: string
  star_pos: string
}

const props = defineProps<{ whispers: WhisperLite[] }>()
const emit = defineEmits<{ (e: 'open', id: number): void }>()

const host = ref<HTMLDivElement | null>(null)
const autoRotate = ref(true)

let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let controls: OrbitControls | null = null
let raf = 0
let disposed = false
let ballsGroup: THREE.Group | null = null
let starsGroup: THREE.Group | null = null
let treeGroup: THREE.Group | null = null
const clouds: THREE.Mesh[] = []
const floaters: Array<{ obj: THREE.Object3D; baseY: number; phase: number; kind: 'ball' | 'star' }> = []
let pickables: Array<{ obj: THREE.Object3D; id: number }> = []
const raycaster = new THREE.Raycaster()
const pointer = new THREE.Vector2()
let downPoint: { x: number; y: number; t: number } | null = null
let resumeTimer = 0
let resizeObserver: ResizeObserver | null = null

const MOOD_HEX: Record<string, string> = {
  calm: '#9fd8c4',
  joy: '#ffd166',
  anxious: '#b3a0ff',
  sad: '#86b6ff',
  angry: '#ff9b8a',
}

function glowTexture(hex: string): THREE.Texture {
  const size = 128
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const ctx = canvas.getContext('2d')!
  const grad = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2)
  grad.addColorStop(0, 'rgba(255,255,255,1)')
  grad.addColorStop(0.3, hex)
  grad.addColorStop(1, 'rgba(255,255,255,0)')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, size, size)
  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  return tex
}

/** 星形贴图：柔光底盘 + 四角尖光条 + 白色亮核，比圆光斑更像"天上的星" */
function starTexture(hex: string): THREE.Texture {
  const size = 128
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const ctx = canvas.getContext('2d')!
  const c = size / 2
  const glow = ctx.createRadialGradient(c, c, 0, c, c, c * 0.62)
  glow.addColorStop(0, 'rgba(255,255,255,0.95)')
  glow.addColorStop(0.42, hex)
  glow.addColorStop(1, 'rgba(255,255,255,0)')
  ctx.fillStyle = glow
  ctx.beginPath()
  ctx.arc(c, c, c, 0, Math.PI * 2)
  ctx.fill()

  ctx.globalCompositeOperation = 'lighter'
  const spike = () => {
    const len = c * 0.97
    const g = ctx.createLinearGradient(c - len, c, c + len, c)
    g.addColorStop(0, 'rgba(255,255,255,0)')
    g.addColorStop(0.5, 'rgba(255,255,255,0.95)')
    g.addColorStop(1, 'rgba(255,255,255,0)')
    ctx.fillStyle = g
    ctx.beginPath()
    ctx.moveTo(c - len, c)
    ctx.lineTo(c, c - 7)
    ctx.lineTo(c + len, c)
    ctx.lineTo(c, c + 7)
    ctx.closePath()
    ctx.fill()
  }
  spike()
  ctx.save()
  ctx.translate(c, c)
  ctx.rotate(Math.PI / 2)
  ctx.translate(-c, -c)
  spike()
  ctx.restore()

  ctx.fillStyle = '#ffffff'
  ctx.beginPath()
  ctx.arc(c, c, 8, 0, Math.PI * 2)
  ctx.fill()

  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  return tex
}

function skyTexture(): THREE.Texture {
  const canvas = document.createElement('canvas')
  canvas.width = 8
  canvas.height = 256
  const ctx = canvas.getContext('2d')!
  const grad = ctx.createLinearGradient(0, 0, 0, 256)
  grad.addColorStop(0, '#5fa8e8')
  grad.addColorStop(0.45, '#8fc6f0')
  grad.addColorStop(0.72, '#cfe6f6')
  grad.addColorStop(1, '#eaf3ee')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 8, 256)
  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  return tex
}

function buildGround(s: THREE.Scene): void {
  const ground = new THREE.Mesh(
    new THREE.CircleGeometry(70, 64),
    new THREE.MeshStandardMaterial({ color: 0x6cbb63, roughness: 1 }),
  )
  ground.rotation.x = -Math.PI / 2
  ground.position.y = -0.02
  s.add(ground)

  const inner = new THREE.Mesh(
    new THREE.CircleGeometry(26, 64),
    new THREE.MeshStandardMaterial({ color: 0x5aa955, roughness: 1 }),
  )
  inner.rotation.x = -Math.PI / 2
  inner.position.y = 0
  s.add(inner)
}

function buildTree(s: THREE.Scene): void {
  treeGroup = new THREE.Group()

  const trunkMat = new THREE.MeshStandardMaterial({ color: 0x7c4f2b, roughness: 0.95 })
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.66, 3.6, 10), trunkMat)
  trunk.position.y = 1.8
  treeGroup.add(trunk)

  const branchMat = new THREE.MeshStandardMaterial({ color: 0x6d4525, roughness: 0.95 })
  const branchA = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.22, 1.6, 7), branchMat)
  branchA.position.set(0.55, 3.3, 0)
  branchA.rotation.z = -0.7
  treeGroup.add(branchA)
  const branchB = branchA.clone()
  branchB.position.set(-0.5, 3.5, 0.4)
  branchB.rotation.z = 0.75
  branchB.rotation.y = 1.2
  treeGroup.add(branchB)

  // 圆冠：一堆低多边形球组合成饱满的圆形树冠（像照片里那棵）
  const blobs: Array<[number, number, number, number, number]> = [
    // x, y, z, radius, greenTone
    [0, 6.4, 0, 2.35, 0.52],
    [-1.55, 6.0, 0.35, 1.75, 0.46],
    [1.6, 6.1, -0.25, 1.7, 0.48],
    [0.35, 5.6, 1.45, 1.6, 0.44],
    [-0.4, 5.7, -1.5, 1.55, 0.42],
    [-1.2, 7.35, -0.6, 1.5, 0.58],
    [1.1, 7.2, 0.55, 1.4, 0.6],
    [0.1, 7.9, -0.1, 1.35, 0.64],
    [-2.2, 6.7, -0.2, 1.2, 0.5],
    [2.15, 6.6, 0.3, 1.15, 0.51],
    [0.9, 5.4, -1.1, 1.1, 0.4],
    [-0.8, 5.3, 1.2, 1.05, 0.39],
  ]
  for (const [x, y, z, r, tone] of blobs) {
    const geo = new THREE.IcosahedronGeometry(r, 1)
    const color = new THREE.Color(0x3f7d34).lerp(new THREE.Color(0x8ecb69), tone)
    const mat = new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.92 })
    const blob = new THREE.Mesh(geo, mat)
    blob.position.set(x, y, z)
    blob.scale.y = 0.82
    blob.rotation.set((x + z) * 0.4, (y + x) * 0.35, 0)
    treeGroup.add(blob)
  }

  treeGroup.position.x = 0
  s.add(treeGroup)
}

function buildClouds(s: THREE.Scene): void {
  const mat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0.88,
    roughness: 1,
    flatShading: true,
  })
  const seeds: Array<[number, number, number, number]> = [
    [-9, 11.5, -14, 1.5],
    [7, 13, -17, 1.9],
    [14, 10, -8, 1.2],
    [-15, 12, -4, 1.35],
    [2, 14.5, -22, 2.1],
    [-6, 10.2, 9, 1.15],
    [12, 12.6, 7, 1.3],
  ]
  for (const [x, y, z, scale] of seeds) {
    const cloud = new THREE.Group()
    const parts = 4
    for (let i = 0; i < parts; i++) {
      const geo = new THREE.IcosahedronGeometry(0.75 + (i % 2) * 0.35, 1)
      const puff = new THREE.Mesh(geo, mat)
      puff.position.set((i - parts / 2) * 0.85, Math.sin(i * 1.7) * 0.25, Math.cos(i * 1.3) * 0.5)
      puff.scale.set(1, 0.75, 0.9)
      cloud.add(puff)
    }
    cloud.position.set(x, y, z)
    cloud.scale.setScalar(scale)
    s.add(cloud)
    clouds.push(cloud as unknown as THREE.Mesh)
  }
}

function ballPosition(branch: string, slot: number, id: number): THREE.Vector3 {
  const angle = ((slot % 8) / 8) * Math.PI * 2 + (id % 7) * 0.21
  if (branch === 'trunk') {
    return new THREE.Vector3(Math.cos(angle) * 0.78, 4.2 + (slot % 3) * 0.3, Math.sin(angle) * 0.78)
  }
  if (branch === 'branch') {
    const r = 2.1
    return new THREE.Vector3(Math.cos(angle) * r, 5.7 + (slot % 3) * 0.35, Math.sin(angle) * r)
  }
  const r = 2.6
  return new THREE.Vector3(Math.cos(angle) * r, 7.0 + (slot % 3) * 0.32, Math.sin(angle) * r)
}

function starPosition(starPos: string, id: number): THREE.Vector3 {
  let az = 0
  let alt = 0
  const [a, b] = (starPos || '').split(':')
  az = Number(a)
  alt = Number(b)
  if (!Number.isFinite(az) || !Number.isFinite(alt)) {
    az = (id * 37) % 100
    alt = 16 + ((id * 53) % 64)
  }
  // 星穹：收在树冠正上方的一小片天区（半径 4.6~6.0、高度 11~13.6），
  // 保证任意角度转动都在相机视野内；原先半径 16 / 高 9~16.5 会甩到视锥外看不见
  const angle = (az / 100) * Math.PI * 2
  const y = 9.2 + (alt / 100) * 1.8
  const radius = 4.2 + ((alt % 4) * 0.5)
  return new THREE.Vector3(Math.cos(angle) * radius, y, Math.sin(angle) * radius)
}

function disposeGroup(group: THREE.Group | null): void {
  if (!group) return
  group.traverse((obj) => {
    const mesh = obj as THREE.Mesh
    if (mesh.geometry) mesh.geometry.dispose()
    const mat = mesh.material as THREE.Material | THREE.Material[] | undefined
    if (Array.isArray(mat)) mat.forEach((m) => m.dispose())
    else if (mat) mat.dispose()
  })
  group.clear()
}

function rebuild(): void {
  if (!scene) return
  if (!ballsGroup) {
    ballsGroup = new THREE.Group()
    scene.add(ballsGroup)
  }
  if (!starsGroup) {
    starsGroup = new THREE.Group()
    scene.add(starsGroup)
  }
  disposeGroup(ballsGroup)
  disposeGroup(starsGroup)
  pickables = []
  floaters.length = 0

  for (const w of props.whispers) {
    if (!w.is_resolved) {
      const color = MOOD_HEX[w.mood] || '#9fd8c4'
      const pos = ballPosition(w.branch, w.slot, w.id)
      const core = new THREE.Mesh(
        new THREE.SphereGeometry(0.26, 18, 14),
        new THREE.MeshStandardMaterial({
          color: new THREE.Color(color),
          emissive: new THREE.Color(color),
          emissiveIntensity: 1.1,
          roughness: 0.3,
        }),
      )
      core.position.copy(pos)
      core.renderOrder = 2
      const halo = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: glowTexture(color),
          transparent: true,
          depthWrite: false,
          depthTest: false,
          blending: THREE.AdditiveBlending,
        }),
      )
      halo.scale.setScalar(2.6)
      halo.renderOrder = 3
      halo.position.copy(pos)
      ballsGroup.add(core)
      ballsGroup.add(halo)
      pickables.push({ obj: core, id: w.id })
      floaters.push({ obj: core, baseY: pos.y, phase: w.id * 0.7, kind: 'ball' })
      floaters.push({ obj: halo, baseY: pos.y, phase: w.id * 0.7, kind: 'ball' })
    } else {
      const color = w.star_color || '#ffd86b'
      const pos = starPosition(w.star_pos, w.id)
      const core = new THREE.Mesh(new THREE.SphereGeometry(0.2, 14, 12), new THREE.MeshBasicMaterial({ color: 0xffffff }))
      core.position.copy(pos)
      core.renderOrder = 2
      const halo = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: starTexture(color),
          transparent: true,
          opacity: 0.95,
          depthWrite: false,
          depthTest: false,
        }),
      )
      halo.scale.setScalar(2.2)
      halo.renderOrder = 3
      halo.position.copy(pos)
      starsGroup.add(core)
      starsGroup.add(halo)
      // 光晕也参与点击，星星本身太小、只认核心会点不中
      pickables.push({ obj: halo, id: w.id })
      pickables.push({ obj: core, id: w.id })
      floaters.push({ obj: halo, baseY: pos.y, phase: w.id * 1.3, kind: 'star' })
    }
  }
}

const FRAME_MS = 1000 / 30
let lastFrame = 0

function loop(): void {
  if (disposed) return
  raf = requestAnimationFrame(loop)
  // 后台标签页不渲染；限 30fps（旋转阻尼仍顺滑），避免手机持续满帧跑 GPU
  if (document.hidden) return
  const nowMs = performance.now()
  if (nowMs - lastFrame < FRAME_MS - 1) return
  lastFrame = nowMs
  const t = nowMs / 1000
  for (const c of clouds) {
    c.position.x += 0.0055
    if (c.position.x > 26) c.position.x = -26
  }
  for (const f of floaters) {
    if (f.kind === 'ball') {
      f.obj.position.y = f.baseY + Math.sin(t * 1.6 + f.phase) * 0.055
    } else {
      // 星星呼吸闪烁，让"天上已有星"一眼能看见
      const wave = Math.sin(t * 1.9 + f.phase)
      const sprite = f.obj as THREE.Sprite
      if (sprite.material) sprite.material.opacity = 0.84 + wave * 0.16
      sprite.scale.setScalar(2.2 * (1 + wave * 0.1))
    }
  }
  controls?.update()
  if (renderer && scene && camera) renderer.render(scene, camera)
}

/** 调试/自动化用：返回当前每颗星在画布内的屏幕坐标 */
function starScreenPoints(): Array<{ id: number; x: number; y: number }> {
  const el = host.value
  if (!el || !camera) return []
  const rect = el.getBoundingClientRect()
  const out: Array<{ id: number; x: number; y: number }> = []
  for (const p of pickables) {
    if (out.some((o) => o.id === p.id)) continue
    const v = p.obj.getWorldPosition(new THREE.Vector3()).project(camera)
    if (v.z > 1) continue
    const x = ((v.x + 1) / 2) * rect.width
    const y = ((1 - v.y) / 2) * rect.height
    if (x >= 0 && x <= rect.width && y >= 0 && y <= rect.height) out.push({ id: p.id, x, y })
  }
  return out
}

defineExpose({ starScreenPoints })

function onPointerDown(e: PointerEvent): void {
  downPoint = { x: e.clientX, y: e.clientY, t: performance.now() }
}

function onPointerUp(e: PointerEvent): void {
  if (!downPoint || !camera || !host.value) return
  const moved = Math.hypot(e.clientX - downPoint.x, e.clientY - downPoint.y)
  const quick = performance.now() - downPoint.t < 700
  downPoint = null
  if (moved > 8 || !quick) return
  const rect = host.value.getBoundingClientRect()
  pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1
  pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1
  raycaster.setFromCamera(pointer, camera)
  const objs = pickables.map((p) => p.obj)
  const hit = raycaster.intersectObjects(objs, false)[0]
  if (hit) {
    const found = pickables.find((p) => p.obj === hit.object)
    if (found) {
      emit('open', found.id)
      return
    }
  }
  // 兜底：星星在屏幕上很小，点在物体投影附近 26px 内也算点中
  const px = e.clientX - rect.left
  const py = e.clientY - rect.top
  let best: { id: number; d: number } | null = null
  for (const p of pickables) {
    const v = p.obj.getWorldPosition(new THREE.Vector3()).project(camera)
    if (v.z > 1) continue
    const sx = ((v.x + 1) / 2) * rect.width
    const sy = ((1 - v.y) / 2) * rect.height
    const d = Math.hypot(sx - px, sy - py)
    if (d <= 26 && (!best || d < best.d)) best = { id: p.id, d }
  }
  if (best) emit('open', best.id)
}

function pauseAutoRotate(): void {
  if (!controls) return
  controls.autoRotate = false
  window.clearTimeout(resumeTimer)
  resumeTimer = window.setTimeout(() => {
    if (controls && autoRotate.value) controls.autoRotate = true
  }, 4000)
}

function init(): void {
  const el = host.value
  if (!el) return
  scene = new THREE.Scene()
  scene.background = skyTexture()
  scene.fog = new THREE.Fog(0xcfe6f6, 34, 78)

  camera = new THREE.PerspectiveCamera(48, el.clientWidth / Math.max(el.clientHeight, 1), 0.1, 200)
  camera.position.set(0, 7.6, 15.6)

  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
  // 手机 DPR 常为 2~3，满分辨率渲染会把像素量放大 4~9 倍，是卡顿主因；这里按屏幕封顶
  const dprLimit = window.matchMedia('(max-width: 768px)').matches ? 1.25 : 1.5
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, dprLimit))
  renderer.setSize(el.clientWidth, el.clientHeight)
  renderer.shadowMap.enabled = false
  el.appendChild(renderer.domElement)
  renderer.domElement.style.display = 'block'
  renderer.domElement.style.touchAction = 'none'

  const hemi = new THREE.HemisphereLight(0xffffff, 0x67a15c, 1.15)
  scene.add(hemi)
  const sun = new THREE.DirectionalLight(0xfff3d6, 1.5)
  sun.position.set(8, 14, 9)
  scene.add(sun)
  const back = new THREE.DirectionalLight(0xbfe0ff, 0.5)
  back.position.set(-10, 8, -12)
  scene.add(back)

  buildGround(scene)
  buildTree(scene)
  buildClouds(scene)
  rebuild()

  controls = new OrbitControls(camera, renderer.domElement)
  controls.target.set(0, 6.9, 0)
  controls.enablePan = false
  controls.enableDamping = true
  controls.dampingFactor = 0.08
  controls.minDistance = 8
  controls.maxDistance = 26
  controls.minPolarAngle = 0.25
  controls.maxPolarAngle = 1.45
  controls.autoRotate = true
  controls.autoRotateSpeed = 0.55
  controls.addEventListener('start', pauseAutoRotate)

  el.addEventListener('pointerdown', onPointerDown)
  el.addEventListener('pointerup', onPointerUp)

  resizeObserver = new ResizeObserver(() => {
    if (!renderer || !camera || !el) return
    const w = el.clientWidth
    const h = Math.max(el.clientHeight, 1)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
  })
  resizeObserver.observe(el)

  loop()
}

watch(
  () => props.whispers,
  () => rebuild(),
  { deep: true },
)

watch(autoRotate, (v) => {
  if (controls) controls.autoRotate = v
})

onMounted(init)

onBeforeUnmount(() => {
  disposed = true
  cancelAnimationFrame(raf)
  window.clearTimeout(resumeTimer)
  resizeObserver?.disconnect()
  const el = host.value
  if (el) {
    el.removeEventListener('pointerdown', onPointerDown)
    el.removeEventListener('pointerup', onPointerUp)
  }
  disposeGroup(ballsGroup)
  disposeGroup(starsGroup)
  treeGroup?.traverse((obj) => {
    const mesh = obj as THREE.Mesh
    mesh.geometry?.dispose?.()
    const mat = mesh.material as THREE.Material | undefined
    mat?.dispose?.()
  })
  controls?.dispose()
  renderer?.dispose()
  if (renderer?.domElement?.parentElement) renderer.domElement.parentElement.removeChild(renderer.domElement)
  renderer = null
  scene = null
  camera = null
})
</script>

<template>
  <div class="mood3d">
    <div ref="host" class="mood3d__canvas" />
    <div class="mood3d__hud">
      <span class="mood3d__hint">拖动旋转 360° · 双指缩放 · 点树上的光球看心事</span>
      <el-switch v-model="autoRotate" size="small" active-text="自动转" inline-prompt style="--el-switch-on-color: #7fb3ff" />
    </div>
    <div class="mood3d__legend">
      <span><i class="dot dot--ball" />树上 = 还没放下</span>
      <span><i class="dot dot--star" />天上 = 已经放下</span>
    </div>
  </div>
</template>

<style scoped>
.mood3d {
  position: relative;
  width: 100%;
  height: 430px;
  border-radius: 16px;
  overflow: hidden;
  background: linear-gradient(180deg, #5fa8e8, #cfe6f6 70%, #eaf3ee);
}

.mood3d__canvas {
  position: absolute;
  inset: 0;
  cursor: grab;
}

.mood3d__canvas:active {
  cursor: grabbing;
}

.mood3d__hud {
  position: absolute;
  top: 10px;
  left: 12px;
  right: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  pointer-events: none;
}

.mood3d__hint {
  font-size: 12px;
  color: #fff;
  background: rgba(20, 40, 60, 0.35);
  padding: 4px 10px;
  border-radius: 999px;
  backdrop-filter: blur(4px);
}

.mood3d__hud :deep(.el-switch) {
  pointer-events: auto;
}

.mood3d__legend {
  position: absolute;
  bottom: 10px;
  left: 12px;
  display: flex;
  gap: 14px;
  font-size: 12px;
  color: #14323f;
  background: rgba(255, 255, 255, 0.72);
  padding: 4px 10px;
  border-radius: 999px;
}

.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 4px;
}

.dot--ball {
  background: #9fd8c4;
  box-shadow: 0 0 6px #9fd8c4;
}

.dot--star {
  background: #ffd86b;
  box-shadow: 0 0 6px #ffd86b;
}

@media (max-width: 640px) {
  .mood3d {
    height: 360px;
    border-radius: 12px;
  }
  .mood3d__hint {
    font-size: 11px;
  }
}
</style>