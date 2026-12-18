/**
 * 云端画图页实测：课程下拉不含语言类课程、系统名为「教育系统」、无 JS 错误，附截图
 * 运行：node scripts/verify_drawing_no_english.mjs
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
  for (const h of await page.$$('button')) {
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
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--no-proxy-server'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1366, height: 900 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2500)
const inputs = await page.$$('input')
await inputs[0].type('2024001')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(4000)

await page.goto(BASE + '/#/student/drawing', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(4000)

chk('页面标题已是「教育系统」', (await page.title()).includes('教育系统'), await page.title())

// 打开课程下拉，读取全部选项
const wrappers = await page.$$('.el-select__wrapper')
chk('画图页存在课程下拉', wrappers.length > 0, 'wrapper=' + wrappers.length)
await wrappers[0].click()
await sleep(900)
const options = await page.evaluate(() =>
  [...document.querySelectorAll('.el-select-dropdown__item')]
    .filter((el) => el.getBoundingClientRect().height > 0)
    .map((el) => el.innerText.trim()),
)
chk('下拉里能看到课程选项', options.length > 0, JSON.stringify(options))
chk('下拉不含「大学英语」', !options.some((o) => o.includes('英语')), JSON.stringify(options))
chk('下拉仍含数据结构 / Web 应用开发', options.some((o) => o.includes('数据结构')) && options.some((o) => o.includes('Web 应用开发')), JSON.stringify(options))
await page.screenshot({ path: OUT + '/drawing-no-english.png', fullPage: false })

// 关掉下拉，再截一张干净页面
await page.keyboard.press('Escape')
await sleep(800)
await page.screenshot({ path: OUT + '/drawing-page.png', fullPage: false })

chk('无 JS 运行时错误', errors.length === 0, errors.join(' | '))
const pass = results.filter((r) => r.c).length
console.log(`\n结果：${pass}/${results.length} 通过`)
await browser.close()
process.exit(pass === results.length ? 0 : 1)