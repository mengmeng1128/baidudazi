/**
 * 云端树洞页实测：分类可回、课程下拉已删、提交走所选分类、无 JS 错误、手机视口截图
 * 运行：node scripts/verify_mood_category.mjs
 */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const BASE = process.env.MOOD_BASE || 'https://baidudazi-production.up.railway.app'
const OUT = 'C:/Users/sun06/.qianfan/workspace/sessions/1ca3a78acd7045008769bafc8f9bfcda/2026-12-16/new-chat/artifacts'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []
const chk = (name, cond, detail = '') => {
  results.push({ name, cond })
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : '  -> ' + detail))
}

const clickByText = async (page, text) => {
  const handles = await page.$$('button')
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
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-proxy-server'],
})
const page = await browser.newPage()
await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2500)
const inputs = await page.$$('input')
await inputs[0].type('2024001')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(4000)

await page.goto(BASE + '/#/student/mood', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(5000)

// 1) 顶部课程下拉已删除
const ui = await page.evaluate(() => {
  const text = document.body.innerText
  return {
    selectCount: document.querySelectorAll('.el-select').length,
    hasCourseWord: text.includes('选择课程'),
    hasMoodButtons: ['平静', '开心', '焦虑', '难过', '生气'].filter((m) => text.includes(m)),
    hasBranchButtons: ['埋进树干', '挂在树枝', '放在叶尖'].filter((b) => text.includes(b)),
    hasOldHint: text.includes('不用选分类'),
  }
})
chk('页面无课程下拉（.el-select 数量为 0）', ui.selectCount === 0, 'select=' + ui.selectCount)
chk('页面无「选择课程」文案', !ui.hasCourseWord, ui.hasCourseWord ? '仍存在' : '')
chk('无「不用选分类」旧文案', !ui.hasOldHint, ui.hasOldHint ? '仍存在' : '')
chk('情绪分类 5 个都在', ui.hasMoodButtons.length === 5, ui.hasMoodButtons.join('/'))
chk('位置分类 3 个都在', ui.hasBranchButtons.length === 3, ui.hasBranchButtons.join('/'))

// 2) 选中「开心」+「挂在树枝」并提交，校验请求体走所选分类
const before = await page.evaluate(async () => {
  const token = localStorage.getItem('jw_token')
  const r = await fetch('/api/v1/mood/whispers/my', { headers: { Authorization: 'Bearer ' + token } })
  const v = await r.json()
  return Array.isArray(v) ? v.length : -1
})

await clickByText(page, '开心')
await sleep(400)
await clickByText(page, '挂在树枝')
await sleep(400)
const marked = await page.evaluate(() => {
  const act = [...document.querySelectorAll('.mood.is-active, .branch.is-active')].map((e) => e.innerText.replace(/\s+/g, ' ').trim())
  return act
})
chk('选中态落在「开心」与「挂在树枝」', marked.length === 2 && marked.join('|').includes('开心') && marked.join('|').includes('挂在树枝'), marked.join(' | '))

const content = '分类回归验证：今天把课程设计做完了，心情很好'
await page.evaluate(() => {
  const ta = document.querySelector('textarea')
  if (ta) {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set
    setter.call(ta, '')
    ta.dispatchEvent(new Event('input', { bubbles: true }))
  }
})
const ta = await page.$('textarea')
await ta.click()
await ta.type(content)
await sleep(400)
const planted = await clickByText(page, '埋到树上')
chk('点得到「埋到树上」', planted, '按钮未找到')
await sleep(3500)

const after = await page.evaluate(async (text) => {
  const token = localStorage.getItem('jw_token')
  const r = await fetch('/api/v1/mood/whispers/my', { headers: { Authorization: 'Bearer ' + token } })
  const v = await r.json()
  const hit = Array.isArray(v) ? v.find((w) => w.content === text) : null
  return { total: Array.isArray(v) ? v.length : -1, hit: hit ? { mood: hit.mood, branch: hit.branch, course: hit.course_name } : null }
}, content)

chk('提交后数量 +1', after.total === before + 1, `${before} -> ${after.total}`)
chk('落库 mood=joy（开心）', after.hit?.mood === 'joy', JSON.stringify(after.hit))
chk('落库 branch=branch（挂在树枝）', after.hit?.branch === 'branch', JSON.stringify(after.hit))
chk('列表里不再显示课程标签', await page.evaluate(() => !document.body.innerText.includes('（王立群）')), '')

// 3) 截图（等对话框关掉再截整页）
await page.keyboard.press('Escape')
await sleep(1200)
await page.evaluate(() => window.scrollTo(0, 0))
await sleep(600)
await page.screenshot({ path: OUT + '/cloud-mood-category.png', fullPage: false })
chk('无 JS 运行时错误', errors.length === 0, errors.join(' | '))

const pass = results.filter((r) => r.cond).length
console.log(`\n结果：${pass}/${results.length} 通过`)
await browser.close()
if (pass !== results.length) process.exit(1)