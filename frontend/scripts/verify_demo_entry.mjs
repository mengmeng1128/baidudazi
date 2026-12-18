/**
 * 云端演示入口实测：打开根路径是否自动进入学生端（无需登录），并截图
 * 运行：node scripts/verify_demo_entry.mjs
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

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--no-proxy-server'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1366, height: 900 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)))

// 模拟"新访客点开链接"：先清掉本地登录态
await page.goto(BASE + '/', { waitUntil: 'networkidle2', timeout: 150000 })
await page.evaluate(() => localStorage.clear())
await page.goto(BASE + '/', { waitUntil: 'networkidle2', timeout: 150000 })
await sleep(1200)
chk('根路径被导向演示入口', page.url().includes('/demo') || page.url().includes('/student'), page.url())

await sleep(9000) // 自动登录（含首次唤醒）
const state = await page.evaluate(async () => {
  const token = localStorage.getItem('jw_token')
  const user = localStorage.getItem('jw_user')
  return { hash: location.hash, token: !!token, user: user ? JSON.parse(user) : null, text: document.body.innerText.slice(0, 200) }
})
chk('自动登录成功并跳到学生端首页', state.hash.startsWith('#/student/home') && state.token, JSON.stringify(state).slice(0, 180))
chk('登录身份是演示学生 2024001', state.user?.username === '2024001' && state.user?.role === 'student', JSON.stringify(state.user))
chk('学生首页内容已渲染', /我的首页|待交作业|我选的课|开始专注/.test(state.text), state.text.replace(/\n+/g, ' ').slice(0, 120))

await page.screenshot({ path: OUT + '/demo-entry.png', fullPage: false })

// 教师/管理员入口
await page.goto(BASE + '/#/demo?role=teacher', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(7000)
const t = await page.evaluate(() => ({ hash: location.hash, user: JSON.parse(localStorage.getItem('jw_user') || 'null') }))
chk('?role=teacher 进入教师工作台', t.hash.startsWith('#/teacher') && t.user?.username === 'T2001', JSON.stringify(t))

await page.goto(BASE + '/#/demo?role=admin', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(7000)
const a = await page.evaluate(() => ({ hash: location.hash, user: JSON.parse(localStorage.getItem('jw_user') || 'null') }))
chk('?role=admin 进入管理员端', a.hash.startsWith('#/admin') && a.user?.username === 'admin', JSON.stringify(a))

chk('无 JS 运行时错误', errors.length === 0, errors.join(' | '))
const pass = results.filter((r) => r.c).length
console.log(`\n结果：${pass}/${results.length} 通过`)
await browser.close()
process.exit(pass === results.length ? 0 : 1)