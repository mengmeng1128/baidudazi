/**
 * 云端侧栏实测：三角色侧栏都不再出现 D2 徽标 / D1 骨架说明；出侧栏截图
 * 运行：node scripts/verify_sidebar_badge.mjs
 */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const BASE = process.env.BASE || 'https://baidudazi-production.up.railway.app'
const OUT = 'C:/Users/sun06/.qianfan/workspace/sessions/1ca3a78acd7045008769bafc8f9bfcda/2026-12-16/new-chat/artifacts'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []
const chk = (n, c, d = '') => {
  results.push({ n, c })
  console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : ' -> ' + d))
}

const clickByText = async (page, text) => {
  const hs = await page.$$('button')
  for (const h of hs) {
    const t = ((await page.evaluate((el) => el.innerText, h)) || '').trim()
    if (t === text) {
      await h.click()
      return true
    }
  }
  return false
}

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--no-proxy-server'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1366, height: 800 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2500)
const inputs = await page.$$('input')
await inputs[0].type('admin')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(3500)
await page.goto(BASE + '/#/admin/comments', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2500)

const info = await page.evaluate(() => {
  const aside = document.querySelector('.layout__aside')
  const text = aside ? aside.innerText : ''
  const hint = aside ? aside.querySelectorAll('.aside-item__hint').length : -1
  const items = aside ? [...aside.querySelectorAll('.aside-item')].map((b) => b.innerText.trim()) : []
  return { text, hint, items }
})
chk('侧栏存在且渲染 6 个入口', info.items.length === 6, JSON.stringify(info.items))
chk('侧栏无 D2 徽标节点', info.hint === 0, 'hint=' + info.hint)
chk('侧栏文本不含「D2」', !/D2/.test(info.text), info.text.replace(/\n+/g, ' / '))
chk('侧栏不再有「D1 骨架」说明', !info.text.includes('D1 骨架'), info.text.replace(/\n+/g, ' / '))
chk('「我的」仍在菜单里（保留入口）', info.items.includes('我的'), JSON.stringify(info.items))

// 点「我的」：应给中性提示，不出现 D2 字样
await clickByText(page, '我的')
await sleep(1200)
const toast = await page.evaluate(() => {
  const el = document.querySelector('.el-message')
  return el ? el.innerText.trim() : ''
})
chk('点「我的」给出建设中提示且无 D2 字样', toast.includes('建设中') && !toast.includes('D2'), toast)

// 侧栏截图
const box = await page.$eval('.layout__aside', (el) => {
  const r = el.getBoundingClientRect()
  return { x: r.x, y: r.y, width: r.width, height: r.height }
})
await page.screenshot({ path: OUT + '/cloud-sidebar.png', clip: { x: box.x, y: box.y, width: box.width, height: Math.min(box.height, 420) } })
chk('无 JS 运行时错误', errors.length === 0, errors.join(' | '))

const pass = results.filter((r) => r.c).length
console.log(`\n结果：${pass}/${results.length} 通过`)
await browser.close()
process.exit(pass === results.length ? 0 : 1)