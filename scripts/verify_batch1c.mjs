/**
 * 批次1-3 断言：助教声线与语速（真实浏览器 + 打桩 speechSynthesis 抓 pitch/rate）。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch1c.mjs ../artifacts/voice-panel.png
 *
 * 判定：
 *   页面有 6 种声线、可选「大叔」并试听，utterance.pitch=0.68；
 *   语速滑块调高后试听 rate 变大；刷新后选择仍在；开语音后自动朗读沿用所选声线。
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT = process.argv[2] ?? '../artifacts/voice-panel.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

mkdirSync(dirname(SHOT), { recursive: true })

const PASS = []
const FAIL = []
function check(name, cond, info = '') {
  ;(cond ? PASS : FAIL).push(name)
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' | ' + info))
}

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1280,1000'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1280, height: 1000 })

const errors = []
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message))
page.on('console', (m) => {
  if (m.type() === 'error') errors.push('console: ' + m.text())
})

// 打桩：speechSynthesis 换成记录器，保留真实 SpeechSynthesisUtterance
await page.evaluateOnNewDocument(() => {
  window.__spoken = []
  const stub = {
    speak(u) {
      window.__spoken.push({ text: String(u.text).slice(0, 24), pitch: u.pitch, rate: u.rate, lang: u.lang })
      // 模拟播放结束（真实浏览器会回调 onend），用于复位试听按钮的 loading
      setTimeout(() => u.onend && u.onend(), 60)
    },
    cancel() {},
    pause() {},
    resume() {},
    getVoices() {
      return []
    },
    addEventListener() {},
    removeEventListener() {},
  }
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, get: () => stub })
})

const clickText = (t) =>
  page.evaluate((txt) => {
    const nodes = [...document.querySelectorAll('button, div, span, li')]
    // 不用 offsetParent 判断：position:fixed 元素的 offsetParent 为 null
    const hit = nodes.find((n) => n.textContent.trim() === txt && n.getBoundingClientRect().height > 0)
    if (!hit) return false
    hit.click()
    return true
  }, t)

const lastSpoken = () => page.evaluate(() => (window.__spoken ?? []).slice(-1)[0] ?? null)

try {
  // 登录
  await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 30000 })
  const inputs = await page.$$('input')
  await inputs[0].type('2024001')
  await inputs[1].type('Demo@123')
  await page.evaluate(() => {
    const btn = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === '登录')
    if (btn) btn.click()
  })
  await page.waitForFunction(() => location.hash.startsWith('#/student/home'), { timeout: 20000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 1800))

  // 进助教页：优先点右下角浮球（.assistant-fab），失败再走 hash
  const viaButton = await page
    .click('.assistant-fab')
    .then(() => true)
    .catch(() => clickText('助教'))
  await page.waitForFunction(() => location.hash.includes('assistant'), { timeout: 12000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 1500))
  const hash = await page.evaluate(() => location.hash)
  check('1 进入助教页（浮球入口=' + viaButton + '）', hash.includes('assistant'), hash)

  // 声线下拉：展开后应有 6 项
  const hasConfig = await page.evaluate(() => !!document.querySelector('.head__config'))
  check('2 助教页出现声线/语速配置区', hasConfig)
  await page.click('.head__config .el-select').catch(() => {})
  await new Promise((r) => setTimeout(r, 700))
  const options = await page.evaluate(() =>
    [...document.querySelectorAll('.el-select-dropdown__item')].map((li) => li.textContent.trim()),
  )
  const expect = ['甜美', '温柔', '青年', '大叔', '机器人', '搞怪']
  check('3 声线提供 6 种', expect.every((n) => options.includes(n)), JSON.stringify(options))

  // 选「大叔」
  await page.evaluate(() => {
    const li = [...document.querySelectorAll('.el-select-dropdown__item')].find((n) => n.textContent.trim() === '大叔')
    li?.click()
  })
  await new Promise((r) => setTimeout(r, 600))
  const presetInStore = await page.evaluate(() => JSON.parse(localStorage.getItem('jw_assistant_voice') || '{}'))
  check('4 选「大叔」写入本地偏好', presetInStore.preset === 'uncle', JSON.stringify(presetInStore))

  // 试听：pitch 应为 0.68
  await clickText('试听')
  await new Promise((r) => setTimeout(r, 900))
  const sp1 = await lastSpoken()
  check(
    '5 试听「大叔」pitch=0.68、rate≈0.95',
    !!sp1 && Math.abs(sp1.pitch - 0.68) < 0.001 && Math.abs(sp1.rate - 0.95) < 0.06,
    JSON.stringify(sp1),
  )

  // 语速调到 75% 位置（≈1.35×），再试听，rate 应变大
  const box = await page.evaluate(() => {
    const el = document.querySelector('.head__config .el-slider__runway')
    if (!el) return null
    const r = el.getBoundingClientRect()
    return { x: r.x, y: r.y, w: r.width, h: r.height }
  })
  if (box) await page.mouse.click(box.x + box.w * 0.75, box.y + box.h / 2)
  await new Promise((r) => setTimeout(r, 600))
  const rateInStore = await page.evaluate(() => JSON.parse(localStorage.getItem('jw_assistant_voice') || '{}'))
  await clickText('试听')
  await new Promise((r) => setTimeout(r, 900))
  const sp2 = await lastSpoken()
  check(
    '6 语速滑块生效（偏好 rate≈1.35，朗读 rate>0.95）',
    !!sp2 && rateInStore.rate > 1.2 && sp2.rate > 0.95,
    `store=${JSON.stringify(rateInStore)} spoken=${JSON.stringify(sp2)}`,
  )

  // 刷新后偏好保留
  await page.reload({ waitUntil: 'networkidle2' })
  await page.waitForFunction(() => location.hash.includes('assistant'), { timeout: 15000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 1600))
  const afterReload = await page.evaluate(() => ({
    store: JSON.parse(localStorage.getItem('jw_assistant_voice') || '{}'),
    text: document.querySelector('.head__config')?.innerText ?? '',
  }))
  check(
    '7 刷新后声线与语速保留',
    afterReload.store.preset === 'uncle' && afterReload.text.includes('大叔'),
    JSON.stringify(afterReload).slice(0, 200),
  )

  // 开语音开关后提问，自动朗读沿用所选声线
  await page.click('.head__row .el-switch').catch(() => {})
  await new Promise((r) => setTimeout(r, 300))
  await clickText('怎么选课？')
  await page.waitForFunction(() => (window.__spoken ?? []).length > 0 && document.body.innerText.includes('助教'), {
    timeout: 25000,
  }).catch(() => {})
  await new Promise((r) => setTimeout(r, 2500))
  const sp3 = await lastSpoken()
  check('8 开语音后回答自动朗读且沿用「大叔」音调', !!sp3 && Math.abs(sp3.pitch - 0.68) < 0.001, JSON.stringify(sp3))

  await page.screenshot({ path: SHOT, fullPage: false })
  console.log('INFO hash=' + hash + ' JS错误=' + errors.length + (errors.length ? ' ' + errors.slice(0, 2).join(' ; ') : ''))
  console.log('INFO 截图=' + SHOT)
} catch (e) {
  check('流程完整执行', false, e.message)
  console.log('INFO JS错误=' + JSON.stringify(errors.slice(0, 5)))
} finally {
  await browser.close()
}

console.log(`\n== 批次1-3 断言：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
process.exit(FAIL.length ? 1 : 0)