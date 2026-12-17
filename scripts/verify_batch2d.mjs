/**
 * 批次2-2 页面联动：学生在画板画图并保存 → 教师在线评图写评语 → 学生看到评语。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch2d.mjs 学生截图 教师截图
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_S = process.argv[2] ?? '../artifacts/drawing-student.png'
const SHOT_T = process.argv[3] ?? '../artifacts/drawing-teacher.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const TITLE = '链表结构示意图'

mkdirSync(dirname(SHOT_S), { recursive: true })
mkdirSync(dirname(SHOT_T), { recursive: true })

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
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1280,1100'],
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
  await new Promise((r) => setTimeout(r, 2600))
  const text = await page.evaluate(() => document.body.innerText)
  await page.screenshot({ path: shot, fullPage: true })
  return { page, text }
}

try {
  // 1) 学生画板：画三笔并保存
  const stu = await openAs('2024001', '#/student/drawing', SHOT_S)
  check('1 学生画图页可达（含画板与我的画作）', ['在线画图', '画板', '我的画作'].every((k) => stu.text.includes(k)), stu.text.slice(0, 160))

  await stu.page.evaluate(() => document.querySelector('canvas.board')?.scrollIntoView({ block: 'center' }))
  await new Promise((r) => setTimeout(r, 500))
  const box = await stu.page.evaluate(() => {
    const el = document.querySelector('canvas.board')
    if (!el) return null
    const r = el.getBoundingClientRect()
    return { x: r.x, y: r.y, w: r.width, h: r.height }
  })
  check('2 画板已渲染并拿到尺寸', !!box && box.w > 200, JSON.stringify(box))

  if (box) {
    const cx = box.x + box.w * 0.2
    const cy = box.y + box.h * 0.4
    await stu.page.mouse.move(cx, cy)
    await stu.page.mouse.down()
    for (let i = 1; i <= 12; i += 1) {
      await stu.page.mouse.move(cx + i * 22, cy + Math.sin(i / 2) * 40)
    }
    await stu.page.mouse.up()
    await stu.page.mouse.move(cx, cy + 90)
    await stu.page.mouse.down()
    await stu.page.mouse.move(cx + 260, cy + 90)
    await stu.page.mouse.up()
    await new Promise((r) => setTimeout(r, 400))
  }
  const strokeText = await stu.page.evaluate(() => document.body.innerText)
  check('3 画板上已产生笔画（笔数 > 0）', /（[1-9]\d* 笔）/.test(strokeText.replace(/\s+/g, ' ')), strokeText.slice(0, 200))

  const titleInput = await stu.page.$('.tools input')
  if (titleInput) await titleInput.type(TITLE)
  const saved = await clickText(stu.page, '保存作品')
  await new Promise((r) => setTimeout(r, 3000))
  const afterSave = await stu.page.evaluate(() => document.body.innerText)
  check(
    '4 保存作品后出现在我的画作且待评图',
    saved && afterSave.includes(TITLE) && afterSave.includes('待评图'),
    afterSave.slice(0, 300),
  )
  await stu.page.screenshot({ path: SHOT_S, fullPage: true })
  await stu.page.close()

  // 2) 教师在线评图
  const tea = await openAs('T2001', cs101 ? `#/teacher/courses/${cs101.id}/drawings` : '#/teacher/courses', SHOT_T)
  check('5 教师评图页可达且列出作品', tea.text.includes('在线评图') && tea.text.includes(TITLE), tea.text.slice(0, 300))

  const reviewInput = await tea.page.$('.composer input')
  let reviewed = false
  if (reviewInput) {
    await reviewInput.type('结构画得清楚，节点和指针标一下会更完整。')
    reviewed = await clickText(tea.page, '保存评语')
  }
  await new Promise((r) => setTimeout(r, 3000))
  const afterReview = await tea.page.evaluate(() => document.body.innerText)
  check('6 教师保存评语后显示已评图与评语', reviewed && afterReview.includes('已评图') && afterReview.includes('节点和指针'), afterReview.slice(0, 400))
  await tea.page.screenshot({ path: SHOT_T, fullPage: true })
  await tea.page.close()

  // 3) 学生端看到评语
  const stu2 = await openAs('2024001', '#/student/drawing', SHOT_S)
  check('7 学生端看到教师评语', stu2.text.includes('已评图') && stu2.text.includes('节点和指针'), stu2.text.slice(0, 400))
  await stu2.page.close()
} catch (e) {
  check('流程完整执行', false, e.message)
} finally {
  await browser.close()
}

console.log(`\n== 批次2-2 页面联动：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
process.exit(FAIL.length ? 1 : 0)