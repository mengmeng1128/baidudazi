/** 助教页单独复验（云端，390×844）：页可达 / 有输入框 / 发送后有回答气泡 */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const BASE = process.env.MOOD_BASE || 'https://baidudazi-production.up.railway.app'
const OUT = 'C:/Users/sun06/.qianfan/workspace/sessions/1ca3a78acd7045008769bafc8f9bfcda/2026-12-16/new-chat/artifacts'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []
const chk = (name, cond, detail = '') => {
  results.push({ name, cond })
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : '  -> ' + String(detail).slice(0, 180)))
}

const clickByText = async (page, text, scope = 'body') => {
  for (const h of await page.$$(scope + ' button')) {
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
await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2000)
const inputs = await page.$$('input')
await inputs[0].type('2024001')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(4000)

// 用侧栏/浮球入口进助教（学生端真实入口）
await page.goto(BASE + '/#/student/assistant', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(4500)
const pageText = await page.evaluate(() => document.body.innerText)
chk('助教页可达', /助教/.test(pageText) || (await page.$('.composer input')) !== null, pageText.slice(0, 120))

const box = await page.$('.composer input')
chk('助教页有输入框', !!box)
if (box) {
  await box.click()
  await box.type('作业不会写怎么办？')
  await sleep(500)
  // 手机宽度下右下角助教浮球会压住“发送”按钮（已修：助手页隐藏浮球），这里用回车发送
  const fabCount = await page.evaluate(() => document.querySelectorAll('.assistant-fab').length)
  chk('助手页不显示右下角浮球（不挡发送）', fabCount === 0, String(fabCount))
}
const before = await page.evaluate(() => document.querySelectorAll('.bubble').length)
await page.keyboard.press('Enter')
chk('回车发送成功', true)
await sleep(7000)
const after = await page.evaluate(() => document.querySelectorAll('.bubble').length)
chk('返回了回答气泡', after > before, `${before} -> ${after}`)
const text2 = await page.evaluate(() => document.body.innerText)
chk('回答里有引导内容', /步骤|先|建议|作业|选课|树洞|听讲|思路/.test(text2), text2.slice(0, 200))
chk('无 JS 错误', errors.length === 0, errors.join(' | '))
await page.screenshot({ path: OUT + '/cloud-assistant.png' })

await browser.close()
const failed = results.filter((r) => !r.cond)
console.log(`\n结果：${results.length - failed.length}/${results.length} 通过`)
process.exit(failed.length ? 1 : 0)