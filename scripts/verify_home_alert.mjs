/**
 * 首页预警条渲染验证（真实浏览器，非接口推断）。
 *
 * 用法（在 frontend 目录运行，便于解析 puppeteer-core）：
 *   node ../scripts/verify_home_alert.mjs 2024003 ../artifacts/home-alert-2024003.png
 *
 * 判定：
 *   PASS 预警条显示：页面出现「有 N 门课程低于 60 分」的 el-alert
 *   PASS 三张数据卡渲染：待交作业 / 最近成绩 / 我选的课
 * 也输出页面实际分数片段与 JS 错误，便于判断空白页原因。
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

// puppeteer-core 装在 frontend/node_modules：按 cwd 解析，脚本需在 frontend 目录下运行
const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const USERNAME = process.argv[2] ?? '2024003'
const SHOT = process.argv[3] ?? '../artifacts/home-alert.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

mkdirSync(dirname(SHOT), { recursive: true })

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1280,960'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1280, height: 960 })

const errors = []
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message))
page.on('console', (m) => {
  if (m.type() === 'error') errors.push('console: ' + m.text())
})

let ok = false
try {
  await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 30000 })
  const inputs = await page.$$('input')
  if (inputs.length < 2) {
    console.log('FAIL 登录表单未渲染，input 数=' + inputs.length)
  } else {
    await inputs[0].type(USERNAME)
    await inputs[1].type('Demo@123')
    await page.evaluate(() => {
      const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === '登录')
      if (btn) btn.click()
    })
    await page
      .waitForFunction(() => location.hash.startsWith('#/student/home'), { timeout: 20000 })
      .catch(() => {})
    await new Promise((r) => setTimeout(r, 2500))

    const hash = await page.evaluate(() => location.hash)
    const alerts = await page.evaluate(() =>
      [...document.querySelectorAll('.el-alert')].map((a) => a.innerText.replace(/\s+/g, ' ').trim()),
    )
    const text = await page.evaluate(() => document.body.innerText)
    await page.screenshot({ path: SHOT, fullPage: true })

    const hasWarn = alerts.some((a) => a.includes('门课程低于 60 分'))
    const hasGreen = alerts.some((a) => a.includes('教务主线已接通'))
    const hasCards = ['待交作业', '最近成绩', '我选的课'].every((k) => text.includes(k))
    const scoreHits = ['53.0', '53', '55.6'].filter((s) => text.includes(s))

    console.log('INFO hash=' + hash)
    console.log('INFO alerts=' + JSON.stringify(alerts))
    console.log('INFO 分数片段=' + JSON.stringify(scoreHits))
    console.log('INFO JS错误=' + errors.length + (errors.length ? ' ' + errors.slice(0, 3).join(' ; ') : ''))
    console.log((hasWarn ? 'PASS' : 'FAIL') + ' 预警条显示（含「门课程低于 60 分」）')
    console.log((hasCards ? 'PASS' : 'FAIL') + ' 三张数据卡渲染（待交作业/最近成绩/我选的课）')
    if (hasGreen) console.log('INFO 当前显示的是绿色主线条，本账号无低于 60 分的课程')
    console.log('INFO 截图=' + SHOT)
    ok = hasWarn && hasCards
  }
} catch (e) {
  console.log('FAIL 渲染过程异常: ' + e.message)
  console.log('INFO JS错误=' + JSON.stringify(errors.slice(0, 5)))
} finally {
  await browser.close()
}

process.exit(ok ? 0 : 1)