/**
 * 手机视口验收（390x844，iPhone 12 尺寸）：登学生首页，检查
 * 1) 无横向滚动（scrollWidth <= innerWidth）
 * 2) 底部 Tab 可见且为 4 项
 * 3) 页面有 viewport meta（自适应前提）
 *
 * 用法（在 frontend 目录运行）：node ../scripts/verify_mobile.mjs 2024001 ../artifacts/mobile-home.png
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const USERNAME = process.argv[2] ?? '2024001'
const SHOT = process.argv[3] ?? '../artifacts/mobile-home.png'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'

mkdirSync(dirname(SHOT), { recursive: true })

const browser = await puppeteer.launch({ executablePath: EDGE, headless: 'new', args: ['--no-sandbox', '--disable-gpu'] })
const page = await browser.newPage()
await page.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 })

const errors = []
page.on('pageerror', (e) => errors.push(e.message))

let ok = false
try {
  await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 30000 })
  const inputs = await page.$$('input')
  if (inputs.length < 2) {
    console.log('FAIL 登录表单未渲染')
  } else {
    await inputs[0].type(USERNAME)
    await inputs[1].type('Demo@123')
    await page.evaluate(() => {
      const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === '登录')
      if (btn) btn.click()
    })
    await page.waitForFunction(() => location.hash.startsWith('#/student/home'), { timeout: 20000 }).catch(() => {})
    await new Promise((r) => setTimeout(r, 2000))

    const m = await page.evaluate(() => {
      const de = document.documentElement
      const tab = document.querySelector('.layout__tabbar')
      const tabBtns = tab ? [...tab.querySelectorAll('button')].map((b) => b.textContent.trim()) : []
      const tabVisible = tab ? getComputedStyle(tab).display !== 'none' : false
      return {
        scrollWidth: de.scrollWidth,
        innerWidth: window.innerWidth,
        overflowX: de.scrollWidth - window.innerWidth,
        tabVisible,
        tabBtns,
        viewportMeta: document.querySelector('meta[name=viewport]')?.getAttribute('content') ?? '',
        cards: ['待交作业', '最近成绩', '我选的课'].filter((k) => document.body.innerText.includes(k)),
      }
    })
    await page.screenshot({ path: SHOT, fullPage: true })

    console.log('INFO ' + JSON.stringify(m))
    console.log('INFO JS错误=' + errors.length)
    console.log('INFO 截图=' + SHOT)
    console.log((m.overflowX <= 1 ? 'PASS' : 'FAIL') + ' 无横向滚动（溢出 ' + m.overflowX + 'px）')
    console.log((m.tabVisible && m.tabBtns.length === 4 ? 'PASS' : 'FAIL') + ' 底部 Tab 4 项可见：' + m.tabBtns.join('/'))
    console.log((m.viewportMeta.includes('width=device-width') ? 'PASS' : 'FAIL') + ' viewport meta 正确')
    ok = m.overflowX <= 1 && m.tabVisible && m.tabBtns.length === 4 && m.viewportMeta.includes('width=device-width')
  }
} catch (e) {
  console.log('FAIL 渲染异常: ' + e.message)
} finally {
  await browser.close()
}
process.exit(ok ? 0 : 1)