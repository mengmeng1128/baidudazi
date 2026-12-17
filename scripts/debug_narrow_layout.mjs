/**
 * 诊断：窄视口下管理员「评论审核」页布局（侧栏与主区挤压）。
 * 用法（在 frontend 目录运行）：node ../scripts/debug_narrow_layout.mjs
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
mkdirSync('../artifacts', { recursive: true })

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu'],
})

for (const vp of [
  { w: 560, h: 900, name: '560' },
  { w: 390, h: 844, name: '390' },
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
  await new Promise((r) => setTimeout(r, 2600))

  const info = await page.evaluate(() => {
    const aside = document.querySelector('.layout__aside')
    const main = document.querySelector('.layout__main')
    const tabbar = document.querySelector('.layout__tabbar')
    const r = (el) => (el ? el.getBoundingClientRect() : null)
    const rect = r(main)
    return {
      asideDisplay: aside ? getComputedStyle(aside).display : 'none-el',
      asideWidth: aside ? Math.round(r(aside).width) : 0,
      mainWidth: rect ? Math.round(rect.width) : 0,
      mainLeft: rect ? Math.round(rect.left) : 0,
      mainTop: rect ? Math.round(rect.top) : 0,
      tabbarDisplay: tabbar ? getComputedStyle(tabbar).display : 'none-el',
      cards: document.querySelectorAll('.el-card').length,
      docScrollWidth: document.documentElement.scrollWidth,
      vw: window.innerWidth,
    }
  })
  console.log(`--- ${vp.name}px ---`, JSON.stringify(info))
  await page.screenshot({ path: `../artifacts/debug-narrow-${vp.name}.png`, fullPage: false })
  await page.close()
}

await browser.close()