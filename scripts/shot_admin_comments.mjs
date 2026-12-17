/**
 * 截图：管理员「评论审核」页（宽屏 + 窄屏），确认有数据且不再像空白。
 * 用法（在 frontend 目录运行）：node ../scripts/shot_admin_comments.mjs
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
mkdirSync('../artifacts', { recursive: true })

const PASS = []
const FAIL = []
function check(name, cond, info = '') {
  ;(cond ? PASS : FAIL).push(name)
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' | ' + info))
}

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu'],
})

for (const vp of [
  { w: 1360, h: 1000, name: 'wide' },
  { w: 560, h: 1000, name: 'narrow' },
]) {
  const page = await browser.newPage()
  await page.setViewport({ width: vp.w, height: vp.h })
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 30000 })
  await page
    .evaluate(() => {
      localStorage.clear()
      location.hash = '#/login'
      location.reload()
    })
    .catch(() => {})
  await page.waitForSelector('input', { timeout: 20000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 800))
  const inputs = await page.$$('input')
  await inputs[0].type('admin')
  await inputs[1].type('Demo@123')
  await page.evaluate(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
    if (b) b.click()
  })
  await new Promise((r) => setTimeout(r, 2600))
  await page.evaluate(() => (location.hash = '#/admin/comments'))
  await new Promise((r) => setTimeout(r, 2800))

  const info = await page.evaluate(() => ({
    rows: document.querySelectorAll('.el-table__body tbody tr').length,
    text: document.body.innerText,
  }))
  check(`[${vp.name}] 评论列表有数据（≥8 行）`, info.rows >= 8, `rows=${info.rows}`)
  check(
    `[${vp.name}] 顶部显示可见/已隐藏统计`,
    info.text.includes('可见') && info.text.includes('已隐藏'),
    info.text.slice(0, 160),
  )
  await page.screenshot({ path: `../artifacts/admin-comments-${vp.name}.png`, fullPage: true })
  await page.close()
}

await browser.close()
console.log(`\n== 评论审核页截图核查：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
if (FAIL.length) process.exit(1)