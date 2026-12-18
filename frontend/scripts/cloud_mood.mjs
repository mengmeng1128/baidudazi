/**
 * 云端树洞实测：打开线上站点 → 登录学生 → 进 3D 树洞 → 截图 → 检查画布与无 JS 错误
 * 运行：node scripts/cloud_mood.mjs
 */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const BASE = process.env.MOOD_BASE || 'https://baidudazi-production.up.railway.app'
const OUT = 'C:/Users/sun06/.qianfan/workspace/sessions/1ca3a78acd7045008769bafc8f9bfcda/2026-12-16/new-chat/artifacts'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []

function chk(name, cond, detail = '') {
  results.push({ name, cond })
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : '  -> ' + detail))
}

const clickByText = async (page, text, scope = 'body') => {
  const handles = await page.$$(scope + ' button')
  for (const h of handles) {
    const t = ((await page.evaluate((el) => el.innerText, h)) || '').trim()
    if (t === text || t.includes(text)) {
      await h.click()
      return true
    }
  }
  return false
}

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader'],
})
const page = await browser.newPage()
await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 90000 })
await sleep(2500)
chk('登录页可打开', (await page.title()).length > 0, await page.title())
const inputs = await page.$$('input')
await inputs[0].type('2024001')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(5000)

await page.goto(BASE + '/#/student/mood', { waitUntil: 'networkidle2', timeout: 90000 })
await sleep(9000)

const canvas = await page.$('canvas')
chk('云端 3D 画布已创建', !!canvas)
chk('云端无 JS 错误', errors.length === 0, errors.join(' | '))
const starText = await page.evaluate(() => document.body.innerText.includes('天上已经有'))
chk('页面出现星星统计文案', starText)
await page.screenshot({ path: OUT + '/cloud-mood3d.png' })

await browser.close()
const failed = results.filter((r) => !r.cond)
console.log(`\n结果：${results.length - failed.length}/${results.length} 通过`)
process.exit(failed.length ? 1 : 0)