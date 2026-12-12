// Recorrido completo del panel «Ronda» en Chromium con el Deska falso contra el
// servidor de simulación: código malo y bueno, nuevo encargo con el CSV de
// ejemplo, revisar (corregir un teléfono y agregar un horario), llamar, en vivo,
// recargar a mitad de la ronda, resultado y «Guardar lista». Deja capturas.
// Uso: node scripts/simulador/panel.mjs [carpeta-capturas] [dark|light]
import fs from 'node:fs'
import { fileURLToPath } from 'node:url'
import { chromium } from '../playwright.mjs'
const OUT = process.argv[2] || 'capturas-panel'
const theme = process.argv[3] || 'dark'
const CSV = fileURLToPath(new URL('../../referencias/ejemplos/agenda-ejemplo.csv', import.meta.url))
fs.mkdirSync(OUT, { recursive: true })
const sdk = fs.readFileSync(new URL('./deska-falso.js', import.meta.url), 'utf8')
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 780, height: 640 }, deviceScaleFactor: 2 })
page.on('console', (m) => console.log('[console]', m.type(), m.text()))
page.on('pageerror', (e) => console.log('[pageerror]', e.message))
await page.route('**/__deska/sdk.js', (r) => r.fulfill({ contentType: 'text/javascript', body: sdk }))
await page.route('**/js/config.js', (r) => r.fulfill({ contentType: 'text/javascript', body: `export const SERVER_URL = 'http://127.0.0.1:${process.env.SIM_PORT || 8000}'` }))
const url = `http://127.0.0.1:5500/index.html?theme=${theme}`
const shot = (n) => page.screenshot({ path: `${OUT}/${n}.png`, fullPage: false })
await page.goto(url)
await page.fill('#code', 'mal')
await page.click('button[type=submit]')
await page.waitForSelector('.error:not(:empty)')
await shot('0-acceso-error')
await page.fill('#code', 'demo-1234')
await page.click('button[type=submit]')
await page.waitForSelector('#who')
await page.fill('#who', 'Consultorio de la Dra. Ana Ruiz')
await page.setInputFiles('input[type=file]', CSV)
await page.click('.chip >> nth=0')
await shot('1-nuevo')
await page.click('button.primary')
await page.waitForSelector('table')
await shot('2-revisar')
// editar: quitar a Pedro y corregir el teléfono de Diego
const rows = page.locator('tbody tr')
console.log('filas', await rows.count(), await page.locator('button.primary').textContent())
await rows.nth(7).locator('input.phone').fill('33 4567 8901')
await rows.nth(7).locator('input.phone').press('Tab')
await page.waitForTimeout(800)
console.log('tras editar', await page.locator('button.primary').textContent(), await rows.nth(7).locator('.issue').textContent())
await page.locator('.slot-input').fill('2026-12-18T19:00')
await page.click('.add-slot button')
await page.waitForTimeout(800)
console.log('horarios', await page.locator('.slot').count())
await page.click('button.primary')
await shot('3-confirmar')
await page.click('dialog button.primary')
await page.waitForSelector('.counters')
await page.waitForTimeout(9500)
await shot('4-en-vivo')
// recarga a mitad
await page.reload()
await page.waitForSelector('.counters, .summary')
console.log('tras recargar sigue en vivo:', await page.locator('h1').textContent(), await page.locator('.events li').count())
await page.waitForSelector('.summary', { timeout: 90000 })
await shot('5-resultado')
await page.click('text=Guardar lista')
await page.waitForTimeout(500)
const log = await page.evaluate(() => window.__deskaLog.filter((x) => x[0] !== 'title'))
console.log(JSON.stringify(log).slice(0, 600))
console.log('resumen:', await page.locator('.summary').textContent())
await browser.close()
