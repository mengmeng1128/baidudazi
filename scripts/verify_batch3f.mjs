/**
 * 批次3-3 页面联动：教师建分组 → 作业按组分发。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch3f.mjs ../artifacts/class-groups.png ../artifacts/distribute.png
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_G = process.argv[2] ?? '../artifacts/class-groups.png'
const SHOT_D = process.argv[3] ?? '../artifacts/distribute.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const GROUP = '2 班'

for (const p of [SHOT_G, SHOT_D]) mkdirSync(dirname(p), { recursive: true })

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
const H = { Authorization: `Bearer ${tTok}`, 'Content-Type': 'application/json' }
const courses = await (await fetch(`${API}/courses`, { headers: H })).json()
const cs101 = courses.find((c) => c.code === 'CS101')

// 预清：同名分组残留（避免重复运行冲突）
const existing = await (await fetch(`${API}/courses/${cs101.id}/classes`, { headers: H })).json()
if (existing.some((g) => g.name === GROUP)) {
  console.log(`（已存在分组「${GROUP}」，脚本跳过创建并直接验证分发）`)
}

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1360,1200'],
})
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
const loginInputs = await page.$$('input')
await loginInputs[0].type('T2001')
await loginInputs[1].type('Demo@123')
await page.evaluate(() => {
  const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
  if (b) b.click()
})
await new Promise((r) => setTimeout(r, 2600))

// ---- 1) 分组页：创建「2 班」
await page.evaluate((id) => (location.hash = `#/teacher/courses/${id}/groups`), cs101.id)
await new Promise((r) => setTimeout(r, 2600))
const groupsPage = await page.evaluate(() => ({
  text: document.body.innerText,
  boxes: document.querySelectorAll('.el-checkbox').length,
}))
check('1 分组页可达且渲染本课学生勾选框', groupsPage.text.includes('班级分组') && groupsPage.boxes >= 3, JSON.stringify(groupsPage.boxes))

const already = existing.some((g) => g.name === GROUP)
if (!already) {
  // 填名称
  const inputs = await page.$$('input')
  const nameBox = inputs.find(async (h) => (await page.evaluate((el) => el.placeholder, h)).includes('实验班'))
  if (nameBox) await nameBox.type(GROUP)
  else await inputs[0].type(GROUP)

  // 勾选前两个学生
  const boxes = await page.$$('.el-checkbox')
  let picked = 0
  for (const b of boxes) {
    if (picked >= 2) break
    await b.click()
    picked += 1
  }
  await new Promise((r) => setTimeout(r, 400))
  // 点「创建分组」
  const btns = await page.$$('button')
  for (const b of btns) {
    const label = await page.evaluate((el) => el.textContent.trim(), b)
    if (label === '创建分组') {
      await b.click()
      break
    }
  }
  await new Promise((r) => setTimeout(r, 2200))
}

const afterCreate = await page.evaluate(() => document.body.innerText)
check('2 分组创建成功并出现在列表（2 人）', afterCreate.includes(GROUP) && afterCreate.includes('2 人'), afterCreate.slice(0, 260))
await page.screenshot({ path: SHOT_G, fullPage: true })

// ---- 2) 作业页：分发到「2 班」
await page.evaluate(() => (location.hash = '#/teacher/assignments'))
await new Promise((r) => setTimeout(r, 2600))
// 下拉默认是第一门课（CS301 无作业），先切到 CS101
await page.click('.el-select')
await new Promise((r) => setTimeout(r, 700))
const switched = await page.evaluate(() => {
  const items = [...document.querySelectorAll('.el-select-dropdown__item')]
  const hit = items.find((i) => i.textContent.includes('CS101'))
  if (hit) {
    hit.click()
    return true
  }
  return false
})
await new Promise((r) => setTimeout(r, 2400))
if (!switched) console.log('（未能切换到 CS101，后续分发断言可能失败）')
let distClicked = false
const opBtns = await page.$$('button')
for (const b of opBtns) {
  const label = await page.evaluate((el) => el.textContent.trim(), b)
  if (label === '分发') {
    await b.click()
    distClicked = true
    break
  }
}
await new Promise((r) => setTimeout(r, 1500))
const dialogText = await page.evaluate(() => {
  const d = [...document.querySelectorAll('.el-dialog')].pop()
  return d ? d.innerText.replace(/\s+/g, ' ') : ''
})
check('3 分发弹窗列出分组', distClicked && dialogText.includes(GROUP), dialogText.slice(0, 200))

// 勾选该组
const dlgBoxes = await page.$$('.el-dialog .el-checkbox')
if (dlgBoxes.length) await dlgBoxes[0].click()
await new Promise((r) => setTimeout(r, 300))
const dlgBtns = await page.$$('.el-dialog button')
for (const b of dlgBtns) {
  const label = await page.evaluate((el) => el.textContent.trim(), b)
  if (label === '保存分发') {
    await b.click()
    break
  }
}
await new Promise((r) => setTimeout(r, 2200))
const toast = await page.evaluate(() => document.body.innerText)
check('4 保存后有分发成功提示', toast.includes('已分发到 1 个分组'), toast.slice(0, 300))
await page.screenshot({ path: SHOT_D, fullPage: true })

check('5 无页面 JS 报错', errors.length === 0, errors.join(' | '))

// 校验后端状态并撤销分发（保持种子干净）
const assigned = await (await fetch(`${API}/assignments`, { headers: H })).json()
const aid = assigned.find((a) => a.course_id === cs101.id)?.id
let targets = { visible_to_all: true, targets: [] }
if (aid) {
  targets = await (await fetch(`${API}/assignments/${aid}/targets`, { headers: H })).json()
}
check('6 后端记录分发目标数 = 1', targets.visible_to_all === false && targets.targets.length === 1, JSON.stringify(targets))
if (aid) {
  await fetch(`${API}/assignments/${aid}/distribute`, { method: 'POST', headers: H, body: JSON.stringify({ class_ids: [] }) })
}

await browser.close()
console.log(`\n== 批次3-3 页面联动：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
if (FAIL.length) {
  for (const f of FAIL) console.log(' -', f)
  process.exit(1)
}
console.log('全部通过')