/**
 * 批次3-1 页面联动：学生埋心事（3D 树）→ 管理员审核通过 → 教师介入 → 学生看到老师回应。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch3b.mjs 学生截图 管理员截图 教师截图
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_S = process.argv[2] ?? '../artifacts/mood-student.png'
const SHOT_A = process.argv[3] ?? '../artifacts/mood-admin.png'
const SHOT_T = process.argv[4] ?? '../artifacts/mood-teacher.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const CONTENT = '这周期中考试和作业撞在一起，晚上总是睡不着，有点撑不住。'
const REPLY = '考试周确实容易堆在一起，你先挑三件最要紧的做，其他的往后放；需要的话课后找我聊十分钟。'

for (const p of [SHOT_S, SHOT_A, SHOT_T]) mkdirSync(dirname(p), { recursive: true })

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
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1280,1200'],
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
  await page.setViewport({ width: 1280, height: 1200 })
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

try {
  // 1) 学生：3D 树 + 埋心事
  const stu = await openAs('2024001', '#/student/mood', SHOT_S)
  const tree = await stu.page.evaluate(() => ({
    tree: !!document.querySelector('.tree'),
    trunk: !!document.querySelector('.trunk'),
    canopy: document.querySelectorAll('.canopy').length,
    transform: getComputedStyle(document.querySelector('.tree')).transform,
  }))
  check('1 3D 树渲染（树干 + 3 层树冠 + 3D 变换）', tree.tree && tree.trunk && tree.canopy === 3 && tree.transform !== 'none', JSON.stringify(tree))

  // 转动树
  const rotated = await clickText(stu.page, '向右转')
  await new Promise((r) => setTimeout(r, 700))
  const afterRotate = await stu.page.evaluate(() => document.querySelector('.tree').style.getPropertyValue('--ry'))
  check('2 可转动树（rotateY 变化）', rotated && afterRotate !== '0deg', `ry=${afterRotate}`)

  // 选心情 + 位置 + 内容
  await clickText(stu.page, '🌪️焦虑') // 文案是 emoji+标签，用包含匹配兜底
  const moodClicked = await stu.page.evaluate(() => {
    const btns = [...document.querySelectorAll('.mood')]
    const hit = btns.find((b) => b.textContent.includes('焦虑'))
    if (hit) hit.click()
    return !!hit
  })
  const branchClicked = await stu.page.evaluate(() => {
    const btns = [...document.querySelectorAll('.branch')]
    const hit = btns.find((b) => b.textContent.includes('挂在树枝'))
    if (hit) hit.click()
    return !!hit
  })
  check('3 可选择心情与埋藏位置', moodClicked && branchClicked)

  const textarea = await stu.page.$('textarea')
  if (textarea) await textarea.type(CONTENT)
  const leavesBefore = await stu.page.evaluate(() => document.querySelectorAll('.leaf').length)
  const planted = await clickText(stu.page, '埋到树上')
  await new Promise((r) => setTimeout(r, 3500))
  const plantedInfo = await stu.page.evaluate(() => ({
    leaves: document.querySelectorAll('.leaf').length,
    dialog: document.querySelector('.el-dialog')?.innerText ?? '',
  }))
  check(
    '4 埋心事成功：树上多了一片叶子（待审核样式）',
    planted && plantedInfo.leaves === leavesBefore + 1,
    JSON.stringify(plantedInfo).slice(0, 220),
  )
  check('5 弹窗显示树洞 AI 的回应', plantedInfo.dialog.includes('树洞回你'), plantedInfo.dialog.slice(0, 160))
  await stu.page.screenshot({ path: SHOT_S, fullPage: true })
  await stu.page.close()

  // 2) 管理员审核
  const adm = await openAs('admin', '#/admin/mood', SHOT_A)
  check('6 管理员待审核列表看到这条心事', adm.text.includes('这周期中考试') || adm.text.includes('考试和作业撞在一起'), adm.text.slice(0, 300))
  const approved = await clickText(adm.page, '通过')
  await new Promise((r) => setTimeout(r, 3000))
  const admAfter = await adm.page.evaluate(() => document.body.innerText)
  check('7 审核通过后从待审核列表消失', approved && !admAfter.includes('考试和作业撞在一起'), admAfter.slice(0, 260))
  await adm.page.screenshot({ path: SHOT_A, fullPage: true })
  await adm.page.close()

  // 3) 教师介入
  const tea = await openAs('T2001', cs101 ? `#/teacher/courses/${cs101.id}/mood` : '#/teacher/courses', SHOT_T)
  check('8 教师看到已审核心事（匿名展示）', tea.text.includes('考试和作业撞在一起'), tea.text.slice(0, 300))
  const teaInput = await tea.page.$('.composer input')
  let replied = false
  if (teaInput) {
    await teaInput.type(REPLY)
    replied = await clickText(tea.page, '回应')
  }
  await new Promise((r) => setTimeout(r, 3200))
  const teaAfter = await tea.page.evaluate(() => document.body.innerText)
  check('9 教师介入后显示「已介入」', replied && teaAfter.includes('已介入'), teaAfter.slice(0, 320))
  await tea.page.screenshot({ path: SHOT_T, fullPage: true })
  await tea.page.close()

  // 4) 学生看到老师回应
  const stu2 = await openAs('2024001', '#/student/mood', SHOT_S)
  check('10 学生端看到老师回应', stu2.text.includes('考试周确实容易堆在一起'), stu2.text.slice(0, 400))
  await stu2.page.close()
} catch (e) {
  check('流程完整执行', false, e.message)
} finally {
  await browser.close()
}

console.log(`\n== 批次3-1 页面联动：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
process.exit(FAIL.length ? 1 : 0)