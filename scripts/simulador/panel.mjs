// Recorrido completo de Ronda v2 contra el servidor de simulación, por la interfaz:
// acceso (código malo y bueno), nueva ronda con «Probar con una agenda de ejemplo»,
// revisar (leyendo y leída), llamar con la confirmación en línea, en vivo (marcando,
// en llamada, cerrando) y la lista trabajada (con una persona desplegada y «Guardar
// lista»). Deja una captura de cada paso y falla si hay errores en la consola.
//
// Uso (desde la raíz, con el simulador corriendo):
//   node scripts/simulador/panel.mjs [web|deska] [light|dark] [carpeta]
// web: la app que sirve el servidor en / (1360 de ancho; antes, bash scripts/sync-web.sh).
// deska: el panel en 5500 con el Deska falso, en la forma compacta (440 de ancho).
// WIDTH y HEIGHT cambian el tamaño (p. ej. 480×760 para las capturas del panel).
import fs from 'node:fs'
import { chromium } from '../playwright.mjs'

const form = process.argv[2] || 'web'
const theme = process.argv[3] || 'light'
const OUT = process.argv[4] || `capturas-${form}-${theme}`
const PORT = process.env.SIM_PORT || 8000
const SERVER = `http://127.0.0.1:${PORT}`
fs.mkdirSync(OUT, { recursive: true })

const browser = await chromium.launch()
const context = await browser.newContext({
  viewport: {
    width: Number(process.env.WIDTH) || (form === 'web' ? 1360 : 440),
    height: Number(process.env.HEIGHT) || (form === 'web' ? 900 : 800),
  },
  deviceScaleFactor: 2,
  colorScheme: theme,
  acceptDownloads: true,
})
const page = await context.newPage()
const problems = []
page.on('console', (m) => m.type() === 'error' && !/status of 401/.test(m.text()) && problems.push(m.text()))
page.on('pageerror', (e) => problems.push(e.message))

if (form === 'deska') {
  const sdk = fs.readFileSync(new URL('./deska-falso.js', import.meta.url), 'utf8')
  await page.route('**/__deska/sdk.js', (r) => r.fulfill({ contentType: 'text/javascript', body: sdk }))
  await page.route('**/js/config.js', (r) =>
    r.fulfill({ contentType: 'text/javascript', body: `export const SERVER_URL = '${SERVER}'` }),
  )
  await page.goto(`http://127.0.0.1:5500/index.html?theme=${theme}`)
} else {
  await page.goto(`${SERVER}/`)
}

let step = 0
const shot = async (name) => page.screenshot({ path: `${OUT}/${String(++step).padStart(2, '0')}-${name}.png` })
const button = (name) => page.getByRole('button', { name, exact: true })

// Acceso
await page.waitForSelector('#code')
await page.waitForTimeout(2200) // la lista de ejemplo se marca sola
await shot('acceso')
await page.fill('#code', 'mal')
await button('Entrar').click()
await page.waitForSelector('#code-err:not(:empty)')
await shot('acceso-error')
await page.fill('#code', 'demo-1234')
await button('Entrar').click()

// Nueva
await page.waitForSelector('#req')
await page.locator('.ideas .lnk').first().click()
await page.getByRole('button', { name: 'Probar con una agenda de ejemplo' }).click()
await page.fill('#from', 'Consultorio de la Dra. Ana Ruiz')
await page.waitForTimeout(400)
await shot('nueva')
await button('Leer lista').click()

// Revisar
await page.waitForSelector('text=Revisa antes de llamar')
await shot('leyendo')
await page.waitForSelector('text=Leímos', { timeout: 30000 })
await page.waitForTimeout(1200)
await shot('revisar')
const call = page.getByRole('button', { name: /^Llamar a \d/ })
await call.click()
await page.waitForTimeout(300)
await shot('revisar-confirmar')
await button('Sí, llamar').click()

// En vivo
await page.waitForSelector('.calls', { timeout: 15000 })
await page.waitForTimeout(1200)
await shot('en-vivo-marcando')
await page.waitForSelector('.call[data-st="talk"]', { timeout: 20000 })
await page.waitForTimeout(1500)
await shot('en-vivo-en-llamada')
await page.waitForSelector('.call.fin', { timeout: 30000 })
await page.waitForTimeout(1500)
await shot('en-vivo-cerrando')

// Lista trabajada
await page.getByRole('button', { name: 'Ver lista trabajada' }).waitFor({ timeout: 90000 })
await page.waitForTimeout(1200)
await shot('en-vivo-terminamos')
await page.getByRole('button', { name: 'Ver lista trabajada' }).click()
await page.waitForSelector('text=Lista trabajada')
await page.waitForTimeout(1200)
await shot('lista-trabajada')
const first = page.locator('button.rr').first()
if (await first.count()) {
  await first.click()
  await page.waitForTimeout(400)
  await shot('lista-trabajada-abierta')
}
await button('Guardar lista').click()
await page.waitForSelector('text=Lista guardada', { timeout: 10000 })

// Tus rondas: en la web, la barra lateral; en Deska, la hoja.
if (form === 'deska') {
  await page.locator('.topbar').getByRole('button', { name: 'Tus rondas' }).click()
  await page.waitForTimeout(500)
  await shot('tus-rondas')
}

await browser.close()
if (problems.length) {
  console.log('FALLA: errores en la consola:\n' + problems.join('\n'))
  process.exit(1)
}
console.log(`Recorrido ${form} ${theme} completo: ${step} capturas en ${OUT}`)
