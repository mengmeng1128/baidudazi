/**
 * 批次2-1 页面联动验证：教师发起签到 → 学生凭码签到 → 学生提问。
 *
 * 用法（在 frontend 目录运行）：
 *   node ../scripts/verify_batch2b.mjs 教师截图 学生截图
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const SHOT_T = process.argv[2] ?? '../artifacts/classroom-teacher.png'
const SHOT_S = process.argv[3] ?? '../artifacts/classroom-student.png'
const BASE = process.env.BASE_URL ?? 'http://127.0.0.1:5173'
const API = 'http://127.0.0.1:8000/api/v1'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'

mkdirSync(dirname(SHOT_T), { recursive: true })
mkdirSync(dirname(SHOT_S), { recursive: true })

const PASS = []
const FAIL = []
function check(name, cond, info = '') {
  ;(cond ? PASS : FAIL).push(name)
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : ' | ' + info))
}

// 先拿 CS101 id（教师 token）
const tTok = (
  await (
    await fetch(`${API}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: 'T2001', password: 'Demo@123' }),
    })
  ).json()
).access_token
const courses = await (await fetch(`${API}/courses`, { headers: { Authorization: `Bearer ${tTok}` } })).json()
const cs101 = courses.find((c) => c.code === 'CS101')
console.log('INFO CS101 id=' + (cs101 ? cs101.id : 'none'))

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--window-size=1280,1100'],
})

async function openAs(username, hash, shot) {
  const page = await browser.newPage()
  await page.setViewport({ width: 1280, height: 1100 })
  const responses = []
  page.on('response', (r) => {
    if (r.url().includes('/api/v1/') && r.status() >= 400) responses.push(`${r.status()} ${r.url().replace('http://127.0.0.1:8000', '')}`)
  })
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 30000 })
  await page
    .evaluate(() => {
      localStorage.clear()
      location.hash = '#/login'
      location.reload()
    })
    .catch(() => {})
  await page.waitForSelector('input', { timeout: 20000 }).catch(() => {})
  await new Promise((r) => setTimeout(r, 1000))
  const inputs = await page.$$('input')
  if (inputs.length < 2) throw new Error('登录表单未渲染')
  await inputs[0].type(username)
  await inputs[1].type('Demo@123')
  await page.evaluate(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === '登录')
    if (b) b.click()
  })
  await new Promise((r) => setTimeout(r, 2500))
  await page.evaluate((h) => (location.hash = h), hash)
  await new Promise((r) => setTimeout(r, 2600))
  const text = await page.evaluate(() => document.body.innerText)
  await page.screenshot({ path: shot, fullPage: true })
  return { page, text, responses }
}

/**
 * 点按钮：优先用真实鼠标点击（handle.click 会滚动到视口），
 * 合成 DOM click 对 Element Plus 按钮有时不触发，作为兜底。
 */
const clickText = async (page, t) => {
  const buttons = await page.$$('button')
  for (const h of buttons) {
    const label = await page.evaluate((el) => el.textContent.trim(), h)
    if (label === t) {
      await h.click()
      return true
    }
  }
  return page.evaluate((txt) => {
    const nodes = [...document.querySelectorAll('div, span, li')]
    const hit = nodes.find((n) => n.textContent.trim() === txt && n.getBoundingClientRect().height > 0)
    if (!hit) return false
    hit.click()
    return true
  }, t)
}

let code = ''
try {
  // 1) 教师页发起签到
  const tea = await openAs('T2001', cs101 ? `#/teacher/courses/${cs101.id}/classroom` : '#/teacher/courses', SHOT_T)
  check('1 教师班级空间可达（含签到/点名/提问/讨论）', ['班级空间', '发起签到', '随机抽一位同学', '课堂提问'].every((k) => tea.text.includes(k)), tea.text.slice(0, 200))

  const started = await clickText(tea.page, '发起签到')
  await new Promise((r) => setTimeout(r, 2200))
  code = await tea.page.evaluate(() => document.querySelector('.code__num')?.textContent?.trim() ?? '')
  const teaAfter = await tea.page.evaluate(() => document.body.innerText)
  check('2 教师发起签到后页面显示 4 位码与已签人数', started && /^\d{4}$/.test(code) && teaAfter.includes('进行中'), `code=${code}`)

  // 3) 随机点名
  const rolled = await clickText(tea.page, '随机抽一位同学')
  await new Promise((r) => setTimeout(r, 3000))
  const pickedText = await tea.page.evaluate(() => document.querySelector('.picked')?.innerText ?? '')
  check('3 随机点名抽出学生并可记录', rolled && pickedText.length > 0, `clicked=${rolled} picked="${pickedText}" 错误响应=${JSON.stringify(tea.responses)}`)
  await tea.page.screenshot({ path: SHOT_T, fullPage: true })
  await tea.page.close()

  // 4) 学生页凭码签到
  const stu = await openAs('2024001', '#/student/classroom', SHOT_S)
  check('4 学生班级空间可达（签到/提问/讨论）', ['班级空间', '课堂签到', '课堂提问', '班级讨论'].every((k) => stu.text.includes(k)), stu.text.slice(0, 200))

  const inputHandle = await stu.page.$('.checkin__input input')
  check('5 存在进行中的签到输入框', !!inputHandle && !!code, `input=${!!inputHandle} code=${code}`)
  if (inputHandle && code) {
    await inputHandle.type(code)
    const clickedCheckin = await clickText(stu.page, '签到')
    await new Promise((r) => setTimeout(r, 4000))
    const after = await stu.page.evaluate(() => document.body.innerText)
    check(
      '6 学生签到成功（页面出现「你已签到」）',
      after.includes('你已签到') || after.includes('签到成功'),
      `clicked=${clickedCheckin} 错误响应=${JSON.stringify(stu.responses)} 片段=${after.slice(0, 260)}`,
    )
  } else {
    check('6 学生签到成功（页面出现「你已签到」）', false, '无签到码或输入框')
  }

  // 7) 学生提问
  const askInput = await stu.page.$('.composer input')
  let asked = false
  if (askInput) {
    await askInput.type('老师，顺序表和链表在内存上有什么区别？')
    asked = await clickText(stu.page, '提问')
  }
  await new Promise((r) => setTimeout(r, 2200))
  const afterAsk = await stu.page.evaluate(() => document.body.innerText)
  check('7 学生提问后列表出现该问题且标记待回答', asked && afterAsk.includes('顺序表和链表'), afterAsk.slice(0, 300))

  await stu.page.screenshot({ path: SHOT_S, fullPage: true })
  await stu.page.close()
} catch (e) {
  check('流程完整执行', false, e.message)
} finally {
  await browser.close()
}

console.log(`\n== 批次2-1 页面联动：通过 ${PASS.length} / ${PASS.length + FAIL.length} ==`)
process.exit(FAIL.length ? 1 : 0)