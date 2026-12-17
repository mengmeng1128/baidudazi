/**
 * 外部站点可达性检查：打开一个公网地址，报告渲染结果与控制台错误。
 * 用法（在 frontend 目录运行）：node ../scripts/check_site.mjs https://app-gi68ruxfn2m9.miaoda.online 输出图.png
 */
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const require = createRequire(resolve(process.cwd(), 'package.json'))
const puppeteer = require('puppeteer-core')

const URL = process.argv[2]
const SHOT = process.argv[3] ?? '../artifacts/site-check.png'
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
mkdirSync(dirname(SHOT), { recursive: true })

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1280, height: 900 })

const errors = []
page.on('pageerror', (e) => errors.push('pageerror: ' + String(e).slice(0, 160)))
page.on('requestfailed', (r) => errors.push('reqfail: ' + r.url().slice(0, 100) + ' ' + (r.failure()?.errorText ?? '')))
page.on('response', (r) => {
  if (r.status() >= 400) errors.push(`http ${r.status()}: ${r.url().slice(0, 100)}`)
})

const t0 = Date.now()
await page.goto(URL, { waitUntil: 'networkidle2', timeout: 45000 }).catch((e) => errors.push('goto: ' + e.message))
const ms = Date.now() - t0
await new Promise((r) => setTimeout(r, 2500))

const info = await page.evaluate(() => ({
  title: document.title,
  text: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 500),
  htmlLen: (document.body.innerHTML || '').length,
  controls: [...document.querySelectorAll('button, a, input')]
    .slice(0, 10)
    .map((x) => ((x.textContent || x.getAttribute('placeholder') || x.tagName) + '').trim())
    .filter(Boolean),
}))

console.log('URL:', URL)
console.log('加载耗时:', ms, 'ms')
console.log('title:', info.title)
console.log('正文:', info.text)
console.log('控件:', JSON.stringify(info.controls))
console.log('错误:', errors.length ? errors.slice(0, 6) : '无')

await page.screenshot({ path: SHOT, fullPage: false })
await browser.close()