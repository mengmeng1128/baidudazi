/**
 * 教师端改造验收：侧栏 11 个入口 + 一级入口自动落课程子页 + 新旧页面头统一。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_teacher_ui.mjs ../artifacts/teacher-home-new.png ../artifacts/teacher-prestudy.png ../artifacts/teacher-videos.png
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_HOME = process.argv[2] ?? '../artifacts/teacher-home-new.png'
const SHOT_PRE = process.argv[3] ?? '../artifacts/teacher-prestudy.png'
const SHOT_VID = process.argv[4] ?? '../artifacts/teacher-videos.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

for (const p of [SHOT_HOME, SHOT_PRE, SHOT_VID]) mkdirSync(dirname(p), { recursive: true })

const PASS = []
const FAIL = []
function check(name, cond, info = '') {
  ;(cond ? PASS : FAIL).push(name)
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' | ' + info))
}

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1440,1200'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1440, height: 1200 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e)))

const clickSideNav = async (label) => {
  const handle = await page.evaluateHandle((t) => {
    const list = [...document.querySelectorAll('button.aside-item')]
    return list.find((el) => el.textContent.trim().startsWith(t)) || null
  }, label)
  const el = handle.asElement()
  if (!el) return false
  await el.click()
  return true
}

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
const loginInputs = await page.$$('input')
await loginInputs[0].type('T2001')
await loginInputs[1].type('Demo@123')
await page.evaluate(() => {
  const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
  if (b) b.click()
})
await new Promise((r) => setTimeout(r, 2800))

// 1) 侧栏 11 项
const navText = await page.evaluate(() => document.body.innerText)
const EXPECT = ['工作台', '课程', '作业', '成绩', '预习', '班级', '画图', '视频', '树洞', '画像', '分组']
const missing = EXPECT.filter((t) => !navText.includes(t))
check('1 教师侧栏补齐 11 个入口', missing.length === 0, `缺: ${missing.join(',')}`)

// 2) 一级入口「预习」→ 自动进课程预习页
await clickSideNav('预习')
await new Promise((r) => setTimeout(r, 3200))
const pre = await page.evaluate(() => ({ hash: location.hash, text: document.body.innerText }))
check('2 点「预习」自动落到课程预习页', /\/teacher\/courses\/\d+\/prestudy/.test(pre.hash), `hash=${pre.hash}`)
check(
  '3 预习页是标题卡 + 发布表单',
  pre.text.includes('课前预习') && pre.text.includes('发布预习') && pre.text.includes('预习要点'),
  pre.text.slice(0, 200),
)
const noOldHeader = await page.evaluate(() => document.querySelectorAll('.el-page-header').length)
check('4 预习页没有老式 page-header', noOldHeader === 0, `count=${noOldHeader}`)
await page.screenshot({ path: SHOT_PRE, fullPage: true })

// 3) 一级入口「视频」→ 课程视频页
await clickSideNav('视频')
await new Promise((r) => setTimeout(r, 3200))
const vid = await page.evaluate(() => ({ hash: location.hash, text: document.body.innerText }))
check('5 点「视频」落到课程视频页', /\/teacher\/courses\/\d+\/videos/.test(vid.hash), `hash=${vid.hash}`)
check('6 视频页有上传按钮与课程视频列表', vid.text.includes('选择视频并上传') && vid.text.includes('本课程视频'), vid.text.slice(0, 200))
await page.screenshot({ path: SHOT_VID, fullPage: true })

// 4) 课程详情页：标题卡 + 无老横条
await page.evaluate(() => (location.hash = '#/teacher/courses/1'))
await new Promise((r) => setTimeout(r, 2600))
const detail = await page.evaluate(() => ({
  headers: document.querySelectorAll('.el-page-header').length,
  titleCards: document.querySelectorAll('.tph-title-line').length,
  text: document.body.innerText,
}))
check('7 课程详情改为标题卡且无老式横条', detail.headers === 0 && detail.titleCards >= 1, JSON.stringify(detail.headers))
check('8 课程详情仍保留 7 个快捷入口', ['班级空间', '在线评图', '预习', '视频', '班级树洞', '学生画像', '班级分组'].every((t) => detail.text.includes(t)), detail.text.slice(0, 240))
await page.screenshot({ path: SHOT_HOME, fullPage: true })

check('9 无页面 JS 报错', errors.length === 0, errors.join(' | '))

await browser.close()
console.log(`\n== 教师端改造：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
if (FAIL.length) {
  for (const f of FAIL) console.log(' -', f)
  process.exit(1)
}
console.log('全部通过')