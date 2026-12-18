/**
 * 云端管理员「评论审核」页实测：行数/统计徽标/隐藏与恢复可逆/无 JS 错误，附截图
 * 运行：node scripts/verify_admin_comments.mjs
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
  const hs = await page.$$('button')
  for (const h of hs) {
    const t = ((await page.evaluate((el) => el.innerText, h)) || '').trim()
    if (t === text) {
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
await page.setViewport({ width: 1366, height: 800, deviceScaleFactor: 1 })
const errors = []
page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2500)
const inputs = await page.$$('input')
await inputs[0].type('admin')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(3500)

await page.goto(BASE + '/#/admin/comments', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2500)

const snap = () =>
  page.evaluate(() => {
    const rows = [...document.querySelectorAll('.el-table__body tbody tr')]
    const text = document.body.innerText
    const badge = text.match(/可见\s*(\d+)/)
    const hidden = text.match(/已隐藏\s*(\d+)/)
    const states = rows.map((r) => {
      const cells = [...r.querySelectorAll('td')]
      return (cells[5]?.innerText || '').trim()
    })
    return { rows: rows.length, visible: badge ? +badge[1] : -1, hidden: hidden ? +hidden[1] : -1, states }
  })

const s1 = await snap()
chk('页面渲染出评论行', s1.rows >= 8, 'rows=' + s1.rows)
chk('统计徽标为 可见7/已隐藏1', s1.visible === 7 && s1.hidden === 1, JSON.stringify({ v: s1.visible, h: s1.hidden }))

// 隐藏一条可见的 → 再恢复，状态可逆
const hiddenRowIdx = s1.states.findIndex((x) => x.includes('已隐藏'))
const targetRow = s1.states.findIndex((x) => x.includes('可见'))
const rowButtons = await page.$$('.el-table__body tbody tr')
const hideBtn = await rowButtons[targetRow].$$('button')
let hidOk = false
for (const b of hideBtn) {
  const t = ((await page.evaluate((el) => el.innerText, b)) || '').trim()
  if (t === '隐藏') {
    await b.click()
    hidOk = true
    break
  }
}
await sleep(2500)
const s2 = await snap()
chk('点「隐藏」后该行变已隐藏', hidOk && s2.states.filter((x) => x.includes('已隐藏')).length === 2, JSON.stringify(s2.states))
chk('点「隐藏」后统计变 可见6/已隐藏2', s2.visible === 6 && s2.hidden === 2, JSON.stringify({ v: s2.visible, h: s2.hidden }))

const rowButtons2 = await page.$$('.el-table__body tbody tr')
const restore = await rowButtons2[targetRow].$$('button')
for (const b of restore) {
  const t = ((await page.evaluate((el) => el.innerText, b)) || '').trim()
  if (t === '恢复') {
    await b.click()
    break
  }
}
await sleep(2500)
const s3 = await snap()
chk('点「恢复」后回到 可见7/已隐藏1（数据可逆）', s3.visible === 7 && s3.hidden === 1, JSON.stringify({ v: s3.visible, h: s3.hidden }))
chk('已隐藏行保持 1 条（' + (hiddenRowIdx >= 0 ? '原第' + (hiddenRowIdx + 1) + '行' : '未找到') + '）', s3.states.filter((x) => x.includes('已隐藏')).length === 1, JSON.stringify(s3.states))

await page.screenshot({ path: OUT + '/cloud-admin-comments.png', fullPage: false })
chk('无 JS 运行时错误', errors.length === 0, errors.join(' | '))

const pass = results.filter((r) => r.c).length
console.log(`\n结果：${pass}/${results.length} 通过`)
await browser.close()
process.exit(pass === results.length ? 0 : 1)