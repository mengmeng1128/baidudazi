/**
 * 云端（Railway）3D 树洞页面实测：画布渲染 / 无 JS 错误 / 放下心事→星星 / 手机视口截图
 * 运行：node scripts/cloud_mood3d.mjs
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
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-proxy-server'],
})
const page = await browser.newPage()
await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2000)
const inputs = await page.$$('input')
await inputs[0].type('2024001')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(4000)

const seeded = await page.evaluate(async () => {
  const token = localStorage.getItem('jw_token')
  const headers = { Authorization: 'Bearer ' + token }
  let list = []
  for (const path of ['/api/v1/courses/my-enrollments', '/api/v1/enrollments/my']) {
    const r = await fetch(path, { headers })
    if (r.ok) {
      const v = await r.json()
      if (Array.isArray(v)) {
        list = v
        break
      }
    }
  }
  const selected = list.filter((c) => c.status === 'selected')
  const cid = selected.length ? selected[0].course_id : 1
  const res = await fetch('/api/v1/mood/whispers', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify({ course_id: cid, content: '云端复验：这棵树能把心事变成星星', branch: 'leaf', slot: 5, mood: 'calm' }),
  })
  return { cid, status: res.status }
})
console.log('种子心事:', JSON.stringify(seeded))

await page.goto(BASE + '/#/student/mood', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(9000)

const canvas = await page.$('canvas')
chk('3D 画布已创建', !!canvas)
const canvasBox = canvas ? await canvas.boundingBox() : null
chk('画布尺寸正常', !!canvasBox && canvasBox.width > 300 && canvasBox.height > 300, JSON.stringify(canvasBox))
chk('无 JS 错误', errors.length === 0, errors.join(' | '))
await page.screenshot({ path: OUT + '/cloud-mood3d.png' })

const rows = await page.$$('.row')
chk('心事列表非空', rows.length > 0, String(rows.length))

if (rows.length) {
  await rows[0].click()
  await sleep(2000)
  const dlg = await page.$('.el-dialog')
  chk('详情弹窗打开', !!dlg)
  const swatches = await page.$$('.swatch')
  chk('颜色色板渲染', swatches.length >= 10, String(swatches.length))
  await page.screenshot({ path: OUT + '/cloud-mood3d-dialog.png' })

  const picked = await clickByText(page, '我放下了', '.el-dialog')
  chk('点到我放下了', picked)
  await sleep(5000)
  const starred = await page.evaluate(() => document.body.innerText.includes('已变成星星'))
  chk('列表出现已变成星星标记', starred)
  await sleep(2000)
  await page.evaluate(() => document.querySelector('canvas')?.scrollIntoView({ block: 'center' }))
  await sleep(1500)
  await page.screenshot({ path: OUT + '/cloud-mood3d-star.png' })

  await page.keyboard.press('Escape')
  await sleep(1000)
  const starPts = await page.evaluate(() => (window.__moodStars ? window.__moodStars() : []))
  chk('天上有可见的星（投影落在画布内）', starPts.length >= 1, JSON.stringify(starPts).slice(0, 160))
  const sbox = canvas ? await canvas.boundingBox() : null
  if (starPts.length && sbox) {
    await page.mouse.click(sbox.x + starPts[0].x, sbox.y + starPts[0].y)
    await sleep(2400)
    const reopened = await page.evaluate(() => {
      const d = document.querySelector('.el-dialog')
      if (!d) return false
      const r = d.getBoundingClientRect()
      return r.width > 100 && r.height > 60 && /已变成星星|换个颜色/.test(d.innerText)
    })
    chk('点天上的星星能打开详情（弹窗确实可见）', reopened)
    await page.screenshot({ path: OUT + '/cloud-mood3d-star-open.png' })
  }
}

chk('渲染后仍无 JS 错误', errors.length === 0, errors.join(' | '))

await browser.close()
const failed = results.filter((r) => !r.cond)
console.log(`\n结果：${results.length - failed.length}/${results.length} 通过`)
process.exit(failed.length ? 1 : 0)