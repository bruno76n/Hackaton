// Hace la «foto» de una agenda escrita a mano (una hoja de libreta) a partir de
// un CSV con columnas Nombre, Teléfono, Hora y Motivo. Existe para el video:
// la foto que se suelta en el panel tiene que traer los números del demo
// (ALLOWED_DEMO_NUMBERS) para que el modo seguro deje llamarlos, y así se
// regenera en un minuto cuando cambian. Usa Playwright (ver scripts/playwright.mjs)
// y la letra Patrick Hand de Google Fonts; sin red, usa una letra a mano de la Mac
// (Bradley Hand o Noteworthy) y lo avisa.
//
// La usa también scripts/preparar-video.mjs, que arma la agenda del video.
// Uso: node scripts/foto-agenda.mjs <agenda.csv> <salida.png> ["Dra. Ana Ruiz - citas de hoy"]

import fs from 'node:fs'
import { chromium } from './playwright.mjs'

const [csvPath, outPath, title = 'Dra. Ana Ruiz  -  citas de hoy'] = process.argv.slice(2)
if (!csvPath || !outPath) {
  console.error('Uso: node scripts/foto-agenda.mjs <agenda.csv> <salida.png> ["título"]')
  process.exit(1)
}

const [header, ...lines] = fs.readFileSync(csvPath, 'utf8').trim().split(/\r?\n/)
const columns = header.split(',').map((c) => c.trim())
const rows = lines.map((line) => {
  const cells = line.split(',').map((c) => c.trim())
  return Object.fromEntries(columns.map((c, i) => [c, cells[i] ?? '']))
})

const escape = (text) => text.replace(/[&<>"]/g, (ch) => `&#${ch.charCodeAt(0)};`)
// Un poco de desorden de mano: cada renglón se mueve y gira distinto, siempre igual.
const wobble = (i, k) => Math.sin(i * 12.9898 + k * 78.233) * 0.5 + 0.5

const html = `<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Patrick+Hand&display=block" rel="stylesheet">
<style>
  body { margin: 0; background: #77705f; width: 1470px; height: ${380 + rows.length * 140}px; }
  .sheet { position: absolute; inset: 20px 30px 30px 40px; background: #f9f7ef; transform: rotate(-1.4deg);
    box-shadow: 0 6px 24px rgba(0,0,0,.35);
    background-image: repeating-linear-gradient(transparent 0 68px, #b9c7e6 68px 70px); background-position: 0 30px; }
  .sheet::before { content: ''; position: absolute; left: 150px; top: 0; bottom: 0; width: 2px; background: #e39a9a; }
  .ink { font-family: 'Patrick Hand', 'Bradley Hand', 'Noteworthy', 'Segoe Print', cursive; color: #1d2a63; position: absolute; }
  h1 { font-size: 64px; font-weight: 400; left: 200px; top: 110px; margin: 0; transform: rotate(1deg); }
  .row { left: 175px; right: 60px; height: 70px; font-size: 40px; display: grid;
    grid-template-columns: 140px 340px 360px 1fr; align-items: end; }
</style></head><body><div class="sheet">
<h1 class="ink">${escape(title)}</h1>
${rows
  .map(
    (r, i) => `<div class="ink row" style="top:${262 + i * 140}px;transform:translate(${(wobble(i, 1) * 14 - 7).toFixed(1)}px,${(wobble(i, 2) * 8 - 4).toFixed(1)}px) rotate(${(wobble(i, 3) * 1.2 - 0.6).toFixed(2)}deg)">
  <span>${escape(r.Hora)}</span><span>${escape(r.Nombre)}</span><span>${escape(r['Teléfono'])}</span><span>${escape(r.Motivo.toLowerCase())}</span></div>`,
  )
  .join('\n')}
</div></body></html>`

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1470, height: 380 + rows.length * 140 } })
try {
  await page.setContent(html, { waitUntil: 'networkidle', timeout: 20000 })
} catch {
  // Sin red a Google Fonts la página igual se dibuja; abajo se avisa.
}
const handFont = await page.evaluate(async () => {
  await document.fonts.ready
  return [...document.fonts].some((f) => f.family.includes('Patrick Hand') && f.status === 'loaded')
})
if (!handFont) {
  console.log('Aviso: la letra Patrick Hand (Google Fonts) no cargó; la foto salió con la letra a mano de la Mac. Si quieres la de siempre, revisa la red y vuelve a correrlo.')
}
await page.screenshot({ path: outPath })
await browser.close()
console.log(`Listo: ${outPath} (${rows.length} citas)`)
