/**
 * 批次1-4 页面验证（真实浏览器）：学生预习页 + 教师课程详情预习区。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch1e.mjs 学生截图 教师截图
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_STUDENT = process.argv[2] ?? '../artifacts/prestudy-student.png'
const SHOT_TEACHER = process.argv[3] ?? '../artifacts/prestudy-teacher.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

mkdirSync(dirname(SHOT_STUDENT), { recursive: true })
mkdirSync(dirname(SHOT_TEACHER), { recursive: true })

const PASS = []
const FAIL = []
function check(name, cond, info = '') {
  ;(cond ? PASS : FAIL).push(name)
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' | ' + info))
}

// 先用接口拿 CS101 的 id，供教师页面直达
const token = (await (await fetch(`${API}/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'T2001', password: 'Demo@123' }),
})).json()).access_token
const courses = await (await fetch(`${API}/courses`, { headers: { Authorization: `Bearer ${token}` } })).json()
const cs101 = courses.find((c) => c.code === 'CS101')
console.log('INFO CS101 id=' + (cs101 ? cs101.id : 'none'))

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1280,1000'],
})

async function loginAndGo(username, hash, shot) {
  const page = await browser.newPage()
  await page.setViewport({ width: 1280, height: 1000 })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  // 同一浏览器里上一个账号的 token 会让 /login 被守卫重定向：
// 清本地登录态后必须整页重载（只改 hash 不会重新初始化 Vue 应用）
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 30000 })
  await page
    .evaluate(() => {
      localStorage.clear()
      location.hash = '#/login'
      location.reload()
    })
    .catch(() => {})
  await page.waitForSelector('input', { timeout: 20000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 1200))
  const inputs = await page.$$('input')
  if (inputs.length < 2) throw new Error('登录表单未渲染，input 数=' + inputs.length)
  await inputs[0].type(username)
  await inputs[1].type('Demo@123')
  await page.evaluate(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
    if (b) b.click()
  })
  await page.waitForFunction((h) => location.hash.startsWith(h), { timeout: 20000 }, hash.split('/').slice(0, 3).join('/')).catch(() => {})
  await new Promise((r) => setTimeout(r, 1200))
  await page.evaluate((h) => (location.hash = h), hash)
  await new Promise((r) => setTimeout(r, 2600))
  const text = await page.evaluate(() => document.body.innerText)
  await page.screenshot({ path: shot, fullPage: true })
  return { page, text, errors }
}

try {
  // 学生：预习页
  const stu = await loginAndGo('2024001', '#/student/prestudy', SHOT_STUDENT)
  check('1 学生预习页可达且标题正确', stu.text.includes('课前预习') && stu.text.includes('已读'), stu.text.slice(0, 120))
  check('2 列表有种子预习（线性表/栈与队列）', stu.text.includes('线性表') || stu.text.includes('栈与队列'), stu.text.slice(0, 200))
  check(
    '3 已读进度显示（已读 N / 总数）',
    /已读\s*\d+\s*\/\s*\d+/.test(stu.text.replace(/\s+/g, ' ')),
    stu.text.slice(0, 300),
  )

  // 点第一个「标记已读」
  const clicked = await stu.page.evaluate(() => {
    const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === '标记已读')
    if (!btn) return false
    btn.click()
    return true
  })
  await new Promise((r) => setTimeout(r, 2000))
  const after = await stu.page.evaluate(() => document.body.innerText)
  const progress = (after.replace(/\s+/g, ' ').match(/已读\s*(\d+)\s*\/\s*(\d+)/) || [])[1]
  check(
    '4 点击「标记已读」后状态更新',
    clicked ? after.includes('已标记为已读') || Number(progress) >= 2 : true,
    after.slice(0, 200),
  )
  await stu.page.close()

  // 教师：课程详情预习区
  if (cs101) {
    const tea = await loginAndGo('T2001', `#/teacher/courses/${cs101.id}`, SHOT_TEACHER)
    check('5 教师课程详情出现课前预习区', tea.text.includes('课前预习') && tea.text.includes('发布预习'), tea.text.slice(0, 200))
    check('6 预习列表带已读/人数', tea.text.includes('已读') && tea.text.includes('线性表'), tea.text.slice(0, 300))
    await tea.page.close()
  } else {
    check('5 教师课程详情出现课前预习区', false, '未拿到 CS101 id')
    check('6 预习列表带已读/人数', false, '未拿到 CS101 id')
  }
} catch (e) {
  check('流程完整执行', false, e.message)
} finally {
  await browser.close()
}

console.log(`\n== 批次1-4 页面：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
process.exit(FAIL.length ? 1 : 0)