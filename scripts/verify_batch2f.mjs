/**
 * 批次2-3 页面联动：教师上传真实视频（浏览器录 webm）→ 学生端播放。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch2f.mjs 教师截图 学生截图
 */
import { createRequire } from 'node:module'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { tmpdir } from 'node:os'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_T = process.argv[2] ?? '../artifacts/video-teacher.png'
const SHOT_S = process.argv[3] ?? '../artifacts/video-student.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const TITLE = '断言用视频：链表插入演示'

mkdirSync(dirname(SHOT_T), { recursive: true })
mkdirSync(dirname(SHOT_S), { recursive: true })

const PASS = []
const FAIL = []
function check(name, cond, info = '') {
  ;(cond ? PASS : FAIL).push(name)
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' | ' + info))
}

const tTok = (
  await (
    await fetch(`${API}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: 'T2001', password: 'Demo@123' }),
    })
  ).json()
).access_token
const courses = await (await fetch(`${API}/courses`, { headers: { Authorization: `Bearer ${tTok}` } })).json()
const cs101 = courses.find((c) => c.code === 'CS101')

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--autoplay-policy=no-user-gesture-required', '--window-size=1280,1100'],
})

const clickText = async (page, t) => {
  const buttons = await page.$$('button')
  for (const h of buttons) {
    const label = await page.evaluate((el) => el.textContent.trim(), h)
    if (label === t) {
      await h.click()
      return true
    }
  }
  return false
}

async function openAs(username, hash, shot) {
  const page = await browser.newPage()
  await page.setViewport({ width: 1280, height: 1100 })
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 30000 })
  await page
    .evaluate(() => {
      localStorage.clear()
      location.hash = '#/login'
      location.reload()
    })
    .catch(() => {})
  await page.waitForSelector('input', { timeout: 20000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 900))
  const inputs = await page.$$('input')
  if (inputs.length < 2) throw new Error('登录表单未渲染')
  await inputs[0].type(username)
  await inputs[1].type('Demo@123')
  await page.evaluate(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
    if (b) b.click()
  })
  await new Promise((r) => setTimeout(r, 2500))
  await page.evaluate((h) => (location.hash = h), hash)
  await new Promise((r) => setTimeout(r, 2800))
  const text = await page.evaluate(() => document.body.innerText)
  await page.screenshot({ path: shot, fullPage: true })
  return { page, text }
}

const VIDEO_PATH = resolve(tmpdir(), 'jw-verify-clip.webm')

try {
  // 1) 教师页：录一段真实 webm 并上传
  const tea = await openAs('T2001', cs101 ? `#/teacher/courses/${cs101.id}` : '#/teacher/courses', SHOT_T)
  check('1 教师课程详情含「课程视频」上传区', tea.text.includes('课程视频') && tea.text.includes('选择视频并上传'), tea.text.slice(0, 220))

  const b64 = await tea.page.evaluate(async () => {
    const canvas = document.createElement('canvas')
    canvas.width = 320
    canvas.height = 240
    const ctx = canvas.getContext('2d')
    const stream = canvas.captureStream(20)
    const rec = new MediaRecorder(stream, { mimeType: 'video/webm' })
    const chunks = []
    rec.ondataavailable = (e) => chunks.push(e.data)
    rec.start()
    for (let i = 0; i < 18; i += 1) {
      ctx.fillStyle = i % 2 ? '#c96a3d' : '#2c3e70'
      ctx.fillRect(0, 0, 320, 240)
      ctx.fillStyle = '#fff'
      ctx.font = '20px sans-serif'
      ctx.fillText('frame ' + i, 20, 60)
      await new Promise((r) => setTimeout(r, 50))
    }
    await new Promise((r) => {
      rec.onstop = r
      rec.stop()
    })
    const blob = new Blob(chunks, { type: 'video/webm' })
    const bytes = new Uint8Array(await blob.arrayBuffer())
    let bin = ''
    for (let i = 0; i < bytes.length; i += 1) bin += String.fromCharCode(bytes[i])
    return btoa(bin)
  })
  writeFileSync(VIDEO_PATH, Buffer.from(b64, 'base64'))
  check('2 浏览器成功录到可上传 webm', b64.length > 1000, `b64 长度=${b64.length}`)

  const titleInputs = await tea.page.$$('input')
  // 视频标题输入框是「视频标题，留空则用文件名」那个
  let filled = false
  for (const h of titleInputs) {
    const ph = await tea.page.evaluate((el) => el.getAttribute('placeholder') || '', h)
    if (ph.includes('视频标题')) {
      await h.type(TITLE)
      filled = true
      break
    }
  }
  check('3 找到视频标题输入框', filled)

  const fileInput = await tea.page.$('input[type=file]')
  check('4 存在上传文件框', !!fileInput)
  if (fileInput) await fileInput.uploadFile(VIDEO_PATH)
  await new Promise((r) => setTimeout(r, 6000))
  const afterUpload = await tea.page.evaluate(() => document.body.innerText)
  check(
    '5 上传后课程视频列表出现该条（含 MB）',
    afterUpload.includes(TITLE) && /MB/.test(afterUpload),
    afterUpload.slice(-400),
  )
  await tea.page.screenshot({ path: SHOT_T, fullPage: true })
  await tea.page.close()

  // 2) 学生端播放
  const stu = await openAs('2024001', '#/student/videos', SHOT_S)
  check('6 学生课程视频页可达并列出视频', stu.text.includes('课程视频') && stu.text.includes(TITLE), stu.text.slice(0, 300))

  const meta = await stu.page.evaluate(async () => {
    const v = document.querySelector('video')
    if (!v) return { found: false }
    v.muted = true
    try {
      await v.play()
    } catch {
      /* 自动播放被拦截时忽略 */
    }
    await new Promise((r) => setTimeout(r, 2500))
    return {
      found: true,
      readyState: v.readyState,
      videoWidth: v.videoWidth,
      videoHeight: v.videoHeight,
      duration: v.duration,
      currentTime: v.currentTime,
      paused: v.paused,
    }
  })
  check(
    '7 video 元素加载出真实画面（videoWidth>0）',
    !!meta.found && meta.videoWidth > 0,
    JSON.stringify(meta),
  )
  check(
    '8 视频可播放（时长有效且已开始推进）',
    !!meta.duration && meta.duration > 0 && (meta.currentTime > 0 || !meta.paused),
    JSON.stringify(meta),
  )
  await stu.page.screenshot({ path: SHOT_S, fullPage: true })
  await stu.page.close()
} catch (e) {
  check('流程完整执行', false, e.message)
} finally {
  await browser.close()
}

console.log(`\n== 批次2-3 页面联动：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
process.exit(FAIL.length ? 1 : 0)