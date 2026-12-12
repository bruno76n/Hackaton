// Casos límite del panel «Ronda para agentes» con el Deska falso: sin el permiso
// de agente, con el MCP apagado y como página oculta (place=connector). No
// necesita el servidor de simulación, solo el panel servido en el puerto 5600.
// Uso: node scripts/simulador/tablero-limites.mjs [carpeta-capturas]
import fs from 'node:fs'
import { chromium } from '../playwright.mjs'
const OUT = process.argv[2] || 'capturas-limites'
fs.mkdirSync(OUT, { recursive: true })
const sdk = fs.readFileSync(new URL('./deska-falso-agentes.js', import.meta.url), 'utf8')
const browser = await chromium.launch()
async function open(query) {
  const page = await browser.newPage({ viewport: { width: 720, height: 620 }, deviceScaleFactor: 2 })
  const problems = []
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && problems.push(`${m.type()}: ${m.text()}`))
  await page.route('**/__deska/sdk.js', (r) => r.fulfill({ contentType: 'text/javascript', body: sdk }))
  await page.goto(`http://127.0.0.1:5600/index.html?${query}`)
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await page.waitForTimeout(400)
  return { page, problems }
}
// 1. Sin permiso de agente.
let { page, problems } = await open('theme=light&perm=off')
console.log('sin permiso h1:', await page.locator('h1').textContent())
console.log('sin permiso aviso:', await page.locator('.notice.warn').textContent())
console.log('banner visible:', await page.locator('#mcp-off').isVisible())
console.log('llamada del agente:', JSON.stringify(await page.evaluate(() => window.__agentCall('read_task', {}))))
await page.screenshot({ path: `${OUT}/sin-permiso.png` })
console.log('errores:', problems)
// 2. MCP apagado (permiso dado, agent.connected 0).
;({ page, problems } = await open('theme=dark&mcp=off'))
console.log('mcp apagado, banner:', await page.locator('#mcp-off').isVisible(), await page.locator('#mcp-off').textContent())
await page.screenshot({ path: `${OUT}/mcp-apagado.png` })
console.log('errores:', problems)
// 3. Página oculta: responde sin pintar.
;({ page, problems } = await open('place=connector'))
const r = await page.evaluate(() => window.__agentCall('show_task', { task_id: 'abc', people: [{ position: 1, name: 'Ana', phone_display: '33 1234 5678' }] }))
console.log('oculta show_task:', JSON.stringify(r), '| hijos en #app:', await page.locator('#app > *').count())
console.log('oculta read_task:', JSON.stringify((await page.evaluate(() => window.__agentCall('read_task', {}))).result.stage))
console.log('errores:', problems)
await browser.close()
