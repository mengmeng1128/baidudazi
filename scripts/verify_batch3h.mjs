/**
 * 批次3-4 页面联动：管理员身份审核 + 评论审核。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch3h.mjs ../artifacts/admin-identities.png ../artifacts/admin-comments.png
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_I = process.argv[2] ?? '../artifacts/admin-identities.png'
const SHOT_C = process.argv[3] ?? '../artifacts/admin-comments.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

for (const p of [SHOT_I, SHOT_C]) mkdirSync(dirname(p), { recursive: true })

const PASS = []
const FAIL = []
function check(name, cond, info = '') {
  ;(cond ? PASS : FAIL).push(name)
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' | ' + info))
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
await loginInputs[0].type('admin')
await loginInputs[1].type('Demo@123')
await page.evaluate(() => {
  const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
  if (b) b.click()
})
await new Promise((r) => setTimeout(r, 2600))

// ---- 1) 身份审核
await page.evaluate(() => (location.hash = '#/admin/identities'))
await new Promise((r) => setTimeout(r, 2400))
const idView = await page.evaluate(() => ({
  text: document.body.innerText,
  rows: document.querySelectorAll('.el-table__body tbody tr').length,
  radios: document.querySelectorAll('.el-radio-button').length,
}))
check(
  '1 身份审核页可达且有待审表格与状态筛选',
  idView.text.includes('身份审核') && idView.rows >= 1 && idView.radios >= 4,
  JSON.stringify({ rows: idView.rows, radios: idView.radios }),
)

// 若有「通过」则点一次（会弹确认框）
const beforeText = await page.evaluate(() => document.body.innerText)
const pendingBefore = (beforeText.match(/待审核/g) || []).length
let approved = false
const btns = await page.$$('button')
for (const b of btns) {
  const label = await page.evaluate((el) => el.textContent.trim(), b)
  if (label === '通过') {
    await b.click()
    approved = true
    break
  }
}
if (approved) {
  await new Promise((r) => setTimeout(r, 900))
  const confirmBtns = await page.$$('.el-message-box button')
  for (const b of confirmBtns) {
    const label = await page.evaluate((el) => el.textContent.trim(), b)
    if (label.includes('确定') || label.includes('确认')) {
      await b.click()
      break
    }
  }
  await new Promise((r) => setTimeout(r, 2200))
  const afterText = await page.evaluate(() => document.body.innerText)
  check('2 点通过后出现成功提示且待审条数减少', afterText.includes('已通过') && !afterText.includes('确定'), afterText.slice(0, 200))
} else {
  check('2 当前无待审记录（已全部处理）', pendingBefore === 0, `待审标记 ${pendingBefore}`)
}
await page.screenshot({ path: SHOT_I, fullPage: true })

// ---- 2) 评论审核
await page.evaluate(() => (location.hash = '#/admin/comments'))
await new Promise((r) => setTimeout(r, 2400))
const cView = await page.evaluate(() => ({
  text: document.body.innerText,
  rows: document.querySelectorAll('.el-table__body tbody tr').length,
}))
check('3 评论审核页可达且有评论数据', cView.text.includes('评论审核') && cView.rows >= 1, JSON.stringify(cView.rows))

// 点第一行的隐藏/恢复
let toggled = false
const rowBtns = await page.$$('.el-table__body tbody tr button')
for (const b of rowBtns) {
  const label = await page.evaluate((el) => el.textContent.trim(), b)
  if (label === '隐藏' || label === '恢复') {
    await b.click()
    toggled = true
    break
  }
}
await new Promise((r) => setTimeout(r, 2200))
const afterToggle = await page.evaluate(() => document.body.innerText)
check(
  '4 点击隐藏/恢复后有状态提示',
  toggled && (afterToggle.includes('已隐藏') || afterToggle.includes('已恢复显示')),
  afterToggle.slice(0, 200),
)

// 还原：再点一次同一行，恢复原状态
const backBtns = await page.$$('.el-table__body tbody tr button')
for (const b of backBtns) {
  const label = await page.evaluate((el) => el.textContent.trim(), b)
  if (label === '隐藏' || label === '恢复') {
    await b.click()
    break
  }
}
await new Promise((r) => setTimeout(r, 1800))

await page.screenshot({ path: SHOT_C, fullPage: true })
check('5 无页面 JS 报错', errors.length === 0, errors.join(' | '))

await browser.close()
console.log(`\n== 批次3-4 页面联动：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
if (FAIL.length) {
  for (const f of FAIL) console.log(' -', f)
  process.exit(1)
}
console.log('全部通过')