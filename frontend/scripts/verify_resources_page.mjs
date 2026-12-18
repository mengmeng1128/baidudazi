/**
 * 云端课程资料实测：教师侧发布入口 + 学生侧能看到 + 无 JS 错误，附截图
 * 运行：node scripts/verify_resources_page.mjs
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

const login = async (page, username) => {
  await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
  await page.evaluate(() => localStorage.clear())
  await page.reload({ waitUntil: 'networkidle2', timeout: 120000 })
  await sleep(2000)
  const inputs = await page.$$('input')
  await inputs[0].type(username)
  await inputs[1].type('Demo@123')
  await clickByText(page, '登录')
  await sleep(4000)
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

// ---------- 教师侧 ----------
await login(page, 'T2001')
await page.goto(BASE + '/#/teacher/courses/1/resources', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(3500)
const teacherPage = await page.evaluate(() => document.body.innerText)
chk('教师资料页标题含「课程资料」', teacherPage.includes('课程资料'), teacherPage.slice(0, 100))
chk('有「新增资料」与「批量导入」入口', teacherPage.includes('新增资料') && teacherPage.includes('批量导入'), teacherPage.slice(0, 140))

// 用接口登记一条，再看列表是否出现（避免脚本操作对话框）
const created = await page.evaluate(async () => {
  const token = localStorage.getItem('jw_token')
  const r = await fetch('/api/v1/courses/1/resources', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token },
    body: JSON.stringify({
      title: 'SmokeTest 第1章 概述（PPT）',
      kind: 'ppt',
      url: 'https://pan.quark.cn/s/smoketest',
      description: '提取码 test',
    }),
  })
  return { status: r.status, body: await r.json() }
})
chk('教师登记资料 201', created.status === 201, JSON.stringify(created).slice(0, 160))

await page.reload({ waitUntil: 'networkidle2', timeout: 120000 })
await sleep(3000)
const afterCreate = await page.evaluate(() => document.body.innerText)
chk('教师列表出现刚登记的资料', afterCreate.includes('SmokeTest 第1章 概述'), afterCreate.slice(0, 160))
await page.screenshot({ path: OUT + '/resources-teacher.png', fullPage: false })

// ---------- 学生侧 ----------
await login(page, '2024001')
await page.goto(BASE + '/#/student/resources', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(3500)
const studentPage = await page.evaluate(() => document.body.innerText)
chk('学生资料页可打开', studentPage.includes('课程资料'), studentPage.slice(0, 100))
chk('学生能看到老师登记的资料', studentPage.includes('SmokeTest 第1章 概述'), studentPage.slice(0, 200))
// 学生页首次进入时课程下拉要先取选课、再取资料，给足渲染时间
await page
  .waitForFunction(() => document.body.innerText.includes('打开下载页'), { timeout: 20000 })
  .catch(() => {})
await sleep(600)
const studentPage2 = await page.evaluate(() => document.body.innerText)
chk('学生页有「打开下载页」按钮', studentPage2.includes('打开下载页'), studentPage2.slice(0, 160))
await page.screenshot({ path: OUT + '/resources-student.png', fullPage: false })

// ---------- 清理测试数据（用教师 token，学生无写权限） ----------
const cleaned = await page.evaluate(async () => {
  const login = await fetch('/api/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'T2001', password: 'Demo@123' }),
  })
  const token = (await login.json()).access_token
  const headers = { Authorization: 'Bearer ' + token }
  const list = await (await fetch('/api/v1/courses/1/resources', { headers })).json()
  const mine = (Array.isArray(list) ? list : []).filter((x) => String(x.title).startsWith('SmokeTest'))
  for (const row of mine) {
    await fetch('/api/v1/resources/' + row.id, { method: 'DELETE', headers })
  }
  const left = await (await fetch('/api/v1/courses/1/resources', { headers })).json()
  return { deleted: mine.map((x) => x.id), remain: (Array.isArray(left) ? left : []).length }
})
chk('无 JS 运行时错误', errors.length === 0, errors.join(' | '))

console.log(JSON.stringify({ needCleanupIds: cleaned }))
const pass = results.filter((r) => r.c).length
console.log(`\n结果：${pass}/${results.length} 通过`)
await browser.close()
process.exit(pass === results.length ? 0 : 1)