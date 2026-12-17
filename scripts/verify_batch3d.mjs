/**
 * 批次3-2 页面联动：教师课程详情 → 学生画像 → 表格聚合 → 行详情弹窗。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch3d.mjs ../artifacts/profiles-teacher.png
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT = process.argv[2] ?? '../artifacts/profiles-teacher.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

mkdirSync(dirname(SHOT), { recursive: true })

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
const profiles = await (
  await fetch(`${API}/courses/${cs101.id}/student-profiles`, { headers: { Authorization: `Bearer ${tTok}` } })
).json()

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1360,1200'],
})

const clickText = async (page, t) => {
  const buttons = await page.$$('button')
  for (const h of buttons) {
    const label = await page.evaluate((el) => el.textContent.trim().replace(/\s+/g, ' '), h)
    if (label.includes(t)) {
      await h.click()
      return true
    }
  }
  return false
}

const page = await browser.newPage()
await page.setViewport({ width: 1360, height: 1200 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e)))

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
await inputs[0].type('T2001')
await inputs[1].type('Demo@123')
await page.evaluate(() => {
  const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
  if (b) b.click()
})
await new Promise((r) => setTimeout(r, 2600))

await page.evaluate((id) => (location.hash = `#/teacher/courses/${id}`), cs101.id)
await new Promise((r) => setTimeout(r, 2400))
const detailText = await page.evaluate(() => document.body.innerText)
check('1 课程详情页有「学生画像」入口', detailText.includes('学生画像'), detailText.slice(0, 120))

const clicked = await clickText(page, '学生画像')
await new Promise((r) => setTimeout(r, 2600))
const hashNow = await page.evaluate(() => location.hash)
check('2 点击后进入画像路由', clicked && hashNow.includes('/profiles'), `hash=${hashNow}`)

const view = await page.evaluate(() => {
  const rows = document.querySelectorAll('.el-table__body tbody tr')
  const stats = [...document.querySelectorAll('.stat')].map((s) => s.innerText.replace(/\s+/g, ' ').trim())
  return { rows: rows.length, stats, text: document.body.innerText }
})
check('3 画像表格行数等于在选学生数', view.rows === profiles.length && view.rows >= 3, `rows=${view.rows} / api=${profiles.length}`)

const w = profiles.find((p) => p.student_no === '2024003')
check(
  '4 2024003 行显示总评 53 且带预警标签',
  !!w && view.text.includes('2024003') && view.text.includes('53') && view.text.includes('需预警'),
  view.text.slice(0, 200),
)

check(
  '5 顶部统计显示低于 60 分人数 ≥1 与提交率',
  view.stats.some((s) => s.startsWith('低于 60 分')) && view.stats.some((s) => s.includes('作业提交率')),
  JSON.stringify(view.stats),
)

// 点第一行看详情弹窗
const rows = await page.$$('.el-table__body tbody tr')
if (rows.length) await rows[0].click()
await new Promise((r) => setTimeout(r, 1200))
const dialogText = await page.evaluate(() => {
  const d = document.querySelector('.el-dialog')
  return d ? d.innerText.replace(/\s+/g, ' ') : ''
})
check('6 行详情弹窗展示画像与建议', dialogText.includes('的画像') && dialogText.includes('建议'), dialogText.slice(0, 160))

check('7 无页面 JS 报错', errors.length === 0, errors.join(' | '))

await page.screenshot({ path: SHOT, fullPage: true })
await browser.close()

console.log(`\n== 批次3-2 页面联动：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
if (FAIL.length) {
  for (const f of FAIL) console.log(' -', f)
  process.exit(1)
}
console.log('全部通过')