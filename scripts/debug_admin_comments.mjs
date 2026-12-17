/**
 * 诊断：管理员「评论审核」页空白。
 * 用法（在 frontend 目录运行）：node ../scripts/debug_admin_comments.mjs
 */
import { createRequire } from 'node:module'
import { resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1360,1000'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1360, height: 1000 })

const logs = []
page.on('console', (m) => logs.push(`[console.${m.type()}] ${m.text()}`))
page.on('pageerror', (e) => logs.push(`[pageerror] ${String(e)}`))
page.on('requestfailed', (r) => logs.push(`[requestfailed] ${r.url()} ${r.failure()?.errorText}`))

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
await inputs[0].type('admin')
await inputs[1].type('Demo@123')
await page.evaluate(() => {
  const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
  if (b) b.click()
})
await new Promise((r) => setTimeout(r, 2600))

await page.evaluate(() => (location.hash = '#/admin/comments'))
await new Promise((r) => setTimeout(r, 3000))

const state = await page.evaluate(() => {
  const main = document.querySelector('.layout__main')
  return {
    hash: location.hash,
    mainChildCount: main ? main.children.length : -1,
    mainHTML: main ? main.innerHTML.slice(0, 600) : '',
    cards: document.querySelectorAll('.el-card').length,
    tableRows: document.querySelectorAll('.el-table__body tbody tr').length,
    text: (document.body.innerText || '').slice(0, 300),
  }
})

console.log('=== 页面状态 ===')
console.log(JSON.stringify(state, null, 2))
console.log('=== 控制台/错误 ===')
if (!logs.length) console.log('(无)')
for (const l of logs) console.log(l)

await browser.close()