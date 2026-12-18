/**
 * 云端五项页面实测（390×844 Edge）：
 * 1) 助教能问答  2) 专注开始后不会立刻结束（UTC 修复）+ 自定义时长
 * 3) 树洞埋心事不再有情绪/位置分类  4) 画图有形状工具与一键 AI 生成  5) 萌宠有配饰可戴
 */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const BASE = process.env.MOOD_BASE || 'https://baidudazi-production.up.railway.app'
const OUT = 'C:/Users/sun06/.qianfan/workspace/sessions/1ca3a78acd7045008769bafc8f9bfcda/2026-12-16/new-chat/artifacts'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []

function chk(name, cond, detail = '') {
  results.push({ name, cond })
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond ? '' : '  -> ' + String(detail).slice(0, 200)))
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
page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)))

await page.goto(BASE + '/#/login', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(2000)
const inputs = await page.$$('input')
await inputs[0].type('2024001')
await inputs[1].type('Demo@123')
await clickByText(page, '登录')
await sleep(4000)

// ---------- 1) 助教 ----------
await page.goto(BASE + '/#/assistant', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(4000)
const beforeBubbles = await page.evaluate(() => document.querySelectorAll('.bubble').length)
const box = await page.$('.composer input')
if (box) await box.type('作业不会写怎么办？')
const sent = await clickByText(page, '发送')
await sleep(6000)
const afterBubbles = await page.evaluate(() => document.querySelectorAll('.bubble').length)
const answerText = await page.evaluate(() => document.body.innerText.slice(0, 2000))
chk('助教页有输入框并点发送', !!box && sent)
chk('助教返回了回答（气泡增加）', afterBubbles > beforeBubbles, `${beforeBubbles} -> ${afterBubbles}`)
chk('回答含引导内容', /树洞|步骤|先|建议|课程|作业/.test(answerText))
await page.screenshot({ path: OUT + '/cloud-assistant.png' })

// ---------- 2) 专注 ----------
await page.goto(BASE + '/#/student/focus', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(3500)
chk('专注页有自定义时长输入', (await page.$$('.el-input-number')).length >= 1)
const startOk = await clickByText(page, '开始专注')
chk('点开始专注', startOk)
await sleep(12000)
const runningText = await page.evaluate(() => document.body.innerText)
const stillRunning = runningText.includes('专注进行中') && !runningText.includes('本次专注小结')
chk('12 秒后仍在专注（没有刚开始就结束）', stillRunning, runningText.slice(0, 200))
const clock = await page.evaluate(() => document.querySelector('.clock')?.textContent ?? '')
chk('倒计时在递减（不是 00:00）', !!clock && clock.trim() !== '00:00', clock)
await page.screenshot({ path: OUT + '/cloud-focus-running.png' })
const endOk = await clickByText(page, '结束并结算')
await sleep(4000)
chk('结束并结算成功', endOk && (await page.evaluate(() => document.body.innerText.includes('本次专注小结'))))

// ---------- 3) 树洞无分类 ----------
await page.goto(BASE + '/#/student/mood', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(6000)
const moodBtns = await page.evaluate(() => document.querySelectorAll('.mood').length)
const branchBtns = await page.evaluate(() => document.querySelectorAll('.branch').length)
chk('埋心事不再有情绪分类按钮', moodBtns === 0, String(moodBtns))
chk('埋心事不再有位置分类按钮', branchBtns === 0, String(branchBtns))
chk('提示改为“不用选分类”', (await page.evaluate(() => document.body.innerText)).includes('不用选分类'))
await page.screenshot({ path: OUT + '/cloud-mood-nocategory.png' })

// ---------- 4) 画图 ----------
await page.goto(BASE + '/#/student/drawing', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(4000)
const toolsText = await page.evaluate(() => document.body.innerText)
chk('有方形/圆形/三角/直线工具', ['方形', '圆形', '三角', '直线'].every((t) => toolsText.includes(t)))
chk('有“一键 AI 生成”入口', toolsText.includes('一键 AI 生成'))
const strokeCountBefore = await page.evaluate(() => (document.body.innerText.match(/（(\d+) 笔）/) ?? [])[1] ?? '0')
const aiInput = await page.$('input[placeholder*="一键 AI 生成"]')
if (aiInput) await aiInput.type('星空下的山')
const aiOk = await clickByText(page, '一键 AI 生成')
await sleep(6000)
const strokeCountAfter = await page.evaluate(() => (document.body.innerText.match(/（(\d+) 笔）/) ?? [])[1] ?? '0')
chk('点一键 AI 生成', aiOk)
chk('画布笔画数增加', Number(strokeCountAfter) > Number(strokeCountBefore), `${strokeCountBefore} -> ${strokeCountAfter}`)
await page.screenshot({ path: OUT + '/cloud-drawing-ai.png' })

// ---------- 5) 萌宠配饰 ----------
await page.goto(BASE + '/#/student/pet', { waitUntil: 'networkidle2', timeout: 120000 })
await sleep(4000)
const petText = await page.evaluate(() => document.body.innerText)
chk('萌宠页有配饰区（帽子/围巾/耳机/眼镜）', ['帽子', '围巾', '耳机', '眼镜'].every((t) => petText.includes(t)))
const wearOk = await clickByText(page, '针织帽')
await sleep(3500)
const petText2 = await page.evaluate(() => document.body.innerText)
chk('点针织帽后可戴', wearOk && petText2.includes('已戴'), petText2.slice(0, 200))
await page.screenshot({ path: OUT + '/cloud-pet-accessory.png' })

chk('全程无 JS 错误', errors.length === 0, errors.join(' | '))

await browser.close()
const failed = results.filter((r) => !r.cond)
console.log(`\n结果：${results.length - failed.length}/${results.length} 通过`)
process.exit(failed.length ? 1 : 0)