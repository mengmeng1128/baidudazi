/** 诊断：学生资料页为何空（下拉选中课程、DOM 卡片数、接口返回条数） */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const BASE = 'https://baidudazi-production.up.railway.app'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const browser = await puppeteer.launch({ executablePath: EDGE, headless: 'new', args: ['--no-sandbox', '--no-proxy-server'] })
const page = await browser.newPage()
await page.setViewport({ width: 1366, height: 900 })
await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await page.evaluate(() => localStorage.clear())
await page.reload({ waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2000)
const ins = await page.$$('input')
await ins[0].type('2024001')
await ins[1].type('Demo@123')
for (const h of await page.$$('button')) {
  const t = ((await page.evaluate((el) => el.innerText, h)) || '').trim()
  if (t.includes('登录')) { await h.click(); break }
}
await sleep(4000)
await page.goto(BASE + '/#/student/resources', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(4500)

const diag = await page.evaluate(async () => {
  const token = localStorage.getItem('jw_token')
  const headers = { Authorization: 'Bearer ' + token }
  const cards = document.querySelectorAll('.el-card').length
  const sel = document.querySelector('.el-select__selected-item, .el-select__placeholder')
  const selText = sel ? sel.innerText.trim() : ''
  const api = {}
  const en = await fetch('/api/v1/enrollments/my', { headers })
  const rows = en.ok ? await en.json() : []
  for (const c of (Array.isArray(rows) ? rows : []).filter((x) => x.status === 'selected')) {
    const r = await fetch(`/api/v1/courses/${c.course_id}/resources`, { headers })
    const body = await r.json()
    api[c.course_id] = { name: c.name, status: r.status, n: Array.isArray(body) ? body.length : body }
  }
  return { cards, selText, api, text: document.body.innerText.slice(0, 300) }
})
console.log(JSON.stringify(diag, null, 2).slice(0, 1500))
await browser.close()