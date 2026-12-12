// Escenario del video contra el simulador: cinco llamadas al mismo tiempo con los
// papeles del guion (aparta el jueves 4:00, la clave pide ese mismo horario, cancela,
// buzón y «lo más tarde del viernes»). Crea la ronda por la API, le pide al simulador
// esos papeles (POST /__sim/escenario), aprueba, sigue «En vivo» y comprueba que todo
// quede como en el guion. Imprime un resumen y sale con error si algo falla.
// Con --capturas <carpeta>, deja capturas de «En vivo» a mitad del escenario (440 y
// 1360 px, panel en 5500 con el Deska falso) y al final.
//
// Uso (desde la raíz, con el simulador corriendo en SIM_PORT):
//   node scripts/simulador/escenario-video.mjs [--capturas carpeta] [light|dark]
import fs from 'node:fs'

const PORT = process.env.SIM_PORT || 8000
const SERVER = `http://127.0.0.1:${PORT}`
const H = { 'X-Access-Code': 'demo-1234' }
const args = process.argv.slice(2)
const shotsDir = args.includes('--capturas') ? args[args.indexOf('--capturas') + 1] : null
const theme = args.includes('light') ? 'light' : 'dark'

// Los cinco papeles, con los números de prueba del simulador (ver LEEME.md).
const CAST = [
  { name: 'Ana López', phone: '33 1234 5678', e164: '+523312345678', role: 'aparta', at: '10:00' },
  { name: 'Luis Hernández', phone: '33 2345 6789', e164: '+523323456789', role: 'clave', at: '10:30' },
  { name: 'Marta Gómez', phone: '33 3456 7890', e164: '+523334567890', role: 'cancela', at: '11:00' },
  { name: 'Jorge Ramírez', phone: '33 4567 8901', e164: '+523345678901', role: 'buzon', at: '11:30' },
  { name: 'Sofía Torres', phone: '33 5678 9012', e164: '+523356789012', role: 'viernes', at: '12:00' },
]
const REQUEST = 'La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a 7.'
const problems = []
const check = (ok, text) => (ok ? null : problems.push(text))
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const t0 = Date.now()
const secs = () => ((Date.now() - t0) / 1000).toFixed(1).padStart(5)

async function api(path, { method = 'GET', json, form } = {}) {
  const init = { method, headers: { ...H } }
  if (json) {
    init.headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(json)
  }
  if (form) init.body = form
  const r = await fetch(`${SERVER}${path}`, init)
  const body = await r.json()
  if (!r.ok) throw new Error(`${method} ${path}: ${r.status} ${JSON.stringify(body)}`)
  return body
}

// 1. La ronda, leída como la agenda del video.
const csv = ['Nombre,Teléfono,Hora,Motivo', ...CAST.map((p) => `${p.name},${p.phone},${p.at},Consulta`)].join('\n')
const form = new FormData()
form.append('business_name', 'Consultorio de la Dra. Ana Ruiz')
form.append('request_text', REQUEST)
form.append('file', new Blob([csv], { type: 'text/csv' }), 'agenda-video.csv')
const { id } = await api('/v1/tasks', { method: 'POST', form })
let task
for (let i = 0; i < 60; i++) {
  task = await api(`/v1/tasks/${id}`)
  if (task.status !== 'reading') break
  await sleep(500)
}
if (task.callable_count !== CAST.length) {
  console.log(`FALLA: la ronda tiene ${task.callable_count} para llamar, no ${CAST.length}.`)
  process.exit(1)
}
await api('/__sim/escenario', {
  method: 'POST',
  json: { task_id: id, roles: Object.fromEntries(CAST.map((p) => [p.e164, p.role])) },
})

// 2. Capturas (opcional): el panel en 5500 con el Deska falso, ya dentro de esta ronda.
let pages = []
let browser = null
if (shotsDir) {
  const { chromium } = await import('../playwright.mjs')
  fs.mkdirSync(shotsDir, { recursive: true })
  browser = await chromium.launch()
  const sdk = fs.readFileSync(new URL('./deska-falso.js', import.meta.url), 'utf8')
  for (const width of [440, 1360]) {
    const context = await browser.newContext({ viewport: { width, height: 900 }, deviceScaleFactor: 2, colorScheme: theme })
    await context.addInitScript((open) => {
      localStorage.setItem('fake-deska', JSON.stringify({ access_code: 'demo-1234', open_task: open }))
    }, id)
    const page = await context.newPage()
    await page.route('**/__deska/sdk.js', (r) => r.fulfill({ contentType: 'text/javascript', body: sdk }))
    await page.route('**/js/config.js', (r) =>
      r.fulfill({ contentType: 'text/javascript', body: `export const SERVER_URL = '${SERVER}'` }),
    )
    pages.push({ page, width })
  }
}
const shoot = async (name) => {
  for (const { page, width } of pages) await page.screenshot({ path: `${shotsDir}/${name}-${width}.png` })
}

// 3. Llamar y seguir «En vivo».
task = await api(`/v1/tasks/${id}/approve`, { method: 'POST', json: { confirm_count: CAST.length } })
for (const { page } of pages) await page.goto(`http://127.0.0.1:5500/index.html?theme=${theme}`)
console.log(`Ronda ${id}: llamando a ${CAST.length} al mismo tiempo.\n`)

const nameOf = Object.fromEntries(task.people.map((p) => [p.id, p.name]))
let cursor = 0
let midShot = false
for (let i = 0; i < 120 && task.status === 'calling'; i++) {
  await sleep(1000)
  task = await api(`/v1/tasks/${id}`)
  for (const e of task.events.filter((e) => e.id > cursor)) {
    console.log(`${secs()}s  ${(nameOf[e.person_id] || 'Ronda').padEnd(15)} ${e.text}`)
  }
  cursor = task.events.at(-1)?.id ?? cursor
  // Nunca dos personas en el mismo horario.
  const moved = task.people.filter((p) => p.new_slot_label).map((p) => p.new_slot_label)
  check(new Set(moved).size === moved.length, `Dos personas quedaron en el mismo horario: ${moved}`)
  const busy = task.events.some((e) => /que ya estaba apartado$/.test(e.text))
  if (pages.length && busy && !midShot) {
    midShot = true
    await sleep(2500) // que el panel alcance a pintar la frase (sondea cada 1 a 2 s)
    await shoot('en-vivo-mitad')
  }
}

// 4. Comprobaciones del guion.
const said = (await api(`/__sim/escenario/${id}`)).said
const person = (name) => task.people.find((p) => p.name === name)
const slotOf = (p) => task.slots.find((s) => s.status === 'taken' && s.person_id === p.id)
const eventsOf = (p) => task.events.filter((e) => e.person_id === p.id)
check(task.status === 'done', `La ronda no terminó (quedó «${task.status}»).`)

const ana = person('Ana López')
const anaSlot = slotOf(ana)
check(anaSlot && /^Jue/.test(anaSlot.day_label) && anaSlot.time_label === '4:00 pm', '1 (aparta) no quedó en jueves 4:00 pm.')

const luis = person('Luis Hernández')
const luisSlot = slotOf(luis)
const keyLine = (said.clave || [])[0] || ''
check(eventsOf(luis).some((e) => /^Pidió jue \d+, 4:00 pm, que ya estaba apartado$/.test(e.text)), '2 (clave) no tiene el evento «Pidió jue …, 4:00 pm, que ya estaba apartado».')
check(/^Ese horario ya no está disponible\. Los más cercanos libres son .+ y .+\.$/.test(keyLine), `2 (clave) no recibió «ya no está disponible» con dos opciones: «${keyLine}»`)
check(luis.status === 'rescheduled' && luisSlot && luisSlot.id !== anaSlot?.id, '2 (clave) no quedó en otro horario.')

check(person('Marta Gómez').status === 'cancelled', '3 (cancela) no quedó cancelada.')
check(['voicemail', 'no_answer'].includes(person('Jorge Ramírez').status), '4 (buzón) no quedó sin respuesta.')

const sofia = person('Sofía Torres')
const friday = task.slots.filter((s) => /^Vie/.test(s.day_label))
check(slotOf(sofia)?.id === friday.at(-1)?.id, `5 (viernes) no quedó en el último del viernes (${friday.at(-1)?.time_label}).`)

// Textos de cada fila: sin el nombre (salvo «Contestó …»), sin códigos ni claves internas.
for (const p of task.people) {
  for (const e of eventsOf(p)) {
    const first = p.name.split(' ')[0]
    if (e.kind !== 'answered') check(!e.text.includes(first), `Evento de ${p.name} repite el nombre: «${e.text}»`)
    check(!/\bh\d+\b|_|undefined|null/.test(e.text), `Evento de ${p.name} con texto interno: «${e.text}»`)
  }
}
for (const line of Object.values(said).flat()) check(!/\bh\d+\b|_/.test(line), `El agente diría un código: «${line}»`)

if (pages.length) {
  await sleep(1500)
  await shoot('en-vivo-final')
  await browser.close()
}

// 5. Resumen.
console.log('\nCómo quedó cada fila:')
for (const p of task.people) {
  const last = eventsOf(p).at(-1)?.text || ''
  console.log(`  ${p.name.padEnd(15)} ${(p.new_slot_label || p.status_label).padEnd(20)} ${last}`)
}
console.log('\nLo que dijo el agente:')
for (const [role, lines] of Object.entries(said)) for (const line of lines) console.log(`  ${role.padEnd(8)} «${line}»`)
console.log(`\n${task.summary_line}`)
if (problems.length) {
  console.log('\nFALLA:\n  ' + problems.join('\n  '))
  process.exit(1)
}
console.log(`\nEscenario del video en verde (${secs().trim()} s).${shotsDir ? ` Capturas en ${shotsDir}.` : ''}`)
