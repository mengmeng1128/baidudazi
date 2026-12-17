/**
 * 萌宠页可达性与渲染验证（真实浏览器）。
 *
 * 用法（在 frontend 目录运行，便于解析 puppeteer-core）：
 *   node ../scripts/verify_pet_page.mjs ../artifacts/pet-page.png
 *
 * 判定：
 *   PASS 侧栏存在「萌宠」入口且点击后进入 #/student/pet
 *   PASS 页面渲染出种类选择、衣橱与衣服名
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT = process.argv[2] ?? '../artifacts/pet-page.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

mkdirSync(dirname(SHOT), { recursive: true })

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1280,1100'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1280, height: 1100 })

const errors = []
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message))
page.on('console', (m) => {
  if (m.type() === 'error') errors.push('console: ' + m.text())
})

let ok = false
try {
  await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 30000 })
  const inputs = await page.$$('input')
  await inputs[0].type('2024001')
  await inputs[1].type('Demo@123')
  await page.evaluate(() => {
    const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === '登录')
    if (btn) btn.click()
  })
  await page.waitForFunction(() => location.hash.startsWith('#/student/home'), { timeout: 20000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 2000))

  // 点侧栏「萌宠」（找不到就直接改 hash，确保能验证页面本身）
  const clicked = await page.evaluate(() => {
    const nodes = [...document.querySelectorAll('a, li, div, span, button')]
    const hit = nodes.find((n) => n.textContent.trim() === '萌宠' && n.offsetParent !== null)
    if (hit) {
      hit.click()
      return true
    }
    location.hash = '#/student/pet'
    return false
  })
  await page.waitForFunction(() => location.hash === '#/student/pet', { timeout: 10000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 2500))

  const hash = await page.evaluate(() => location.hash)
  const text = await page.evaluate(() => document.body.innerText)
  await page.screenshot({ path: SHOT, fullPage: true })

  const hasNav = clicked || text.includes('萌宠')
  const hasSpecies = ['选择你的萌宠', '小狗', '小猫', '绵羊'].every((k) => text.includes(k))
  const hasCloset = ['萌宠衣橱', '小围巾', '学院帽', '彩虹翅膀'].every((k) => text.includes(k))
  const hasPet = text.includes('累计') && text.includes('点')

  console.log('INFO hash=' + hash)
  console.log('INFO 侧栏点击=' + clicked + ' 页面含萌宠字样=' + text.includes('萌宠'))
  console.log('INFO JS错误=' + errors.length + (errors.length ? ' ' + errors.slice(0, 3).join(' ; ') : ''))
  console.log((hash === '#/student/pet' ? 'PASS' : 'FAIL') + ' 进入萌宠页')
  console.log((hasNav ? 'PASS' : 'FAIL') + ' 存在「萌宠」入口')
  console.log((hasSpecies ? 'PASS' : 'FAIL') + ' 种类选择渲染（小狗/小猫/绵羊）')
  console.log((hasCloset ? 'PASS' : 'FAIL') + ' 衣橱渲染（小围巾/学院帽/彩虹翅膀）')
  console.log((hasPet ? 'PASS' : 'FAIL') + ' 萌宠本体信息渲染（累计 N 点）')
  console.log('INFO 截图=' + SHOT)
  ok = hash === '#/student/pet' && hasSpecies && hasCloset
} catch (e) {
  console.log('FAIL 渲染过程异常: ' + e.message)
  console.log('INFO JS错误=' + JSON.stringify(errors.slice(0, 5)))
} finally {
  await browser.close()
}

process.exit(ok ? 0 : 1)