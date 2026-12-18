/**
 * 云端注册流程实测（修正版）：登录页入口 / 注册页字段 / 学生教师切换 / 真实注册并进入首页 / 重复注册提示
 * 说明：Element Plus 的 radio-button 是 label（不是 button），输入框要从 placeholder 定位，避免把输入打到 radio 上。
 * 运行：node scripts/verify_register_page.mjs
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
  const selectors = ['button', '.el-radio-button__inner', '.el-link', 'a']
  for (const sel of selectors) {
    for (const h of await page.$$(sel)) {
      const t = ((await page.evaluate((el) => el.innerText, h)) || '').trim()
      if (t === text || t.includes(text)) {
        await h.click()
        return true
      }
    }
  }
  return false
}

const fillByPlaceholder = async (page, phPart, text) => {
  const el = await page.$(`input[placeholder*="${phPart}"]`)
  if (!el) return false
  await el.click({ clickCount: 3 })
  await el.type(text)
  return true
}

const pickFirstOption = async (page, wrapperIndex) => {
  const wrappers = await page.$$('.el-select__wrapper')
  if (!wrappers[wrapperIndex]) return false
  await wrappers[wrapperIndex].click()
  await sleep(800)
  for (const it of await page.$$('.el-select-dropdown__item')) {
    const visible = await page.evaluate((el) => {
      const r = el.getBoundingClientRect()
      return r.height > 0 && getComputedStyle(el).visibility !== 'hidden'
    }, it)
    if (visible) {
      await it.click()
      await sleep(400)
      return true
    }
  }
  return false
}

const fillStudentForm = async (page, sno, name, pwd) => {
  const okId = await fillByPlaceholder(page, '2024101', sno)
  const okName = await fillByPlaceholder(page, '真实姓名', name)
  const okMajor = await pickFirstOption(page, 0)
  const okYear = await pickFirstOption(page, 1)
  const okClass = await fillByPlaceholder(page, '计科2401', '计科2401')
  const pwdInputs = await page.$$('input[type=password]')
  if (pwdInputs[0]) {
    await pwdInputs[0].click({ clickCount: 3 })
    await pwdInputs[0].type(pwd)
  }
  if (pwdInputs[1]) {
    await pwdInputs[1].click({ clickCount: 3 })
    await pwdInputs[1].type(pwd)
  }
  return { okId, okName, okMajor, okYear, okClass, pwdCount: pwdInputs.length }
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
chk('登录页出现「学生 / 教师注册」入口',
  (await page.evaluate(() => document.body.innerText)).includes('学生 / 教师注册'))

await clickByText(page, '学生 / 教师注册')
await sleep(2600)
chk('点击后进入注册页 /#/register', page.url().includes('/register'), page.url())

const studentForm = await page.evaluate(() => {
  const t = document.body.innerText
  return {
    t,
    ok: ['学号', '姓名', '专业', '入学年份', '班级', '密码（至少 8 位）', '确认密码'].every((k) => t.includes(k)),
  }
})
chk('学生注册含 学号/姓名/专业/入学年份/班级/密码/确认密码', studentForm.ok, studentForm.t.slice(0, 120))

await clickByText(page, '我是教师')
await sleep(1000)
const teacherText = await page.evaluate(() => document.body.innerText)
chk('切到教师后出现「所属院系」与「职称」', teacherText.includes('所属院系') && teacherText.includes('职称'),
  teacherText.slice(0, 140))
chk('切到教师后不再显示「入学年份」', !teacherText.includes('入学年份'), '')
chk('注册按钮在两种角色下都可见', teacherText.includes('注册并进入'), '')

await clickByText(page, '我是学生')
await sleep(900)
await page.screenshot({ path: OUT + '/register-desktop.png', fullPage: false })

const sno = '20' + String(Date.now()).slice(-6)
const filled = await fillStudentForm(page, sno, '自动化测试生', 'Test@12345')
chk('学生表单各字段都能填上', Object.values(filled).every((v) => v === true || v === 2), JSON.stringify(filled))

await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 })
await sleep(700)
await page.screenshot({ path: OUT + '/register-mobile.png', fullPage: false })
await page.setViewport({ width: 1366, height: 900 })
await sleep(600)

await clickByText(page, '注册并进入')
await sleep(6000)
const after = await page.evaluate(async () => {
  const token = localStorage.getItem('jw_token')
  if (!token) return { token: false, hash: location.hash }
  const r = await fetch('/api/v1/auth/me', { headers: { Authorization: 'Bearer ' + token } })
  return { token: true, me: r.ok ? await r.json() : null, hash: location.hash }
})
chk('注册后直接进入学生端（无需再登录）', after.token && after.hash.startsWith('#/student'), JSON.stringify(after).slice(0, 200))
chk('新账号 /auth/me 返回 student 且学号一致',
  after.me?.role === 'student' && after.me?.username === sno, JSON.stringify(after.me))
await page.screenshot({ path: OUT + '/register-after.png', fullPage: false })

// 重复注册同一学号 → 提示已被注册
// 注意：hash 跳转不会重建 Pinia，登录态会把 /register 直接送回首页；
// 必须先 reload 让 store 从（已清空的）localStorage 重新初始化，再进注册页。
await page.evaluate(() => localStorage.clear())
await page.reload({ waitUntil: 'networkidle2', timeout: 120000 })
await sleep(1500)
await page.goto(BASE + '/#/register', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2600)
chk('重复注册前已回到注册页（未被登录态送回首页）', page.url().includes('/register'), page.url())
await fillStudentForm(page, sno, '重复注册', 'Test@12345')
await clickByText(page, '注册并进入')
await sleep(2000) // ElMessage 默认 3 秒后自动消失，取提示要趁早
const toast = await page.evaluate(() => {
  const els = [...document.querySelectorAll('.el-message')]
  return els.map((e) => e.innerText.trim()).join(' | ')
})
chk('同学号重复注册提示「已被注册」', toast.includes('已被注册'), toast)

chk('无 JS 运行时错误', errors.length === 0, errors.join(' | '))
const pass = results.filter((r) => r.c).length
console.log(`\n结果：${pass}/${results.length} 通过`)
await browser.close()
process.exit(pass === results.length ? 0 : 1)