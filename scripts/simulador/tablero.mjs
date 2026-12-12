// Un agente simulado que hace el recorrido de docs/41-panel-agentes.md contra el
// servidor de simulación (MCP real por HTTP) y el panel «Ronda para agentes» con el
// Deska falso: create_task → show_task → la persona aprueba en el tablero →
// read_approval → exclude_people → start_calls → wait_for_updates/update_rows → fin.
// Uso: node scripts/simulador/tablero.mjs [dark|light] [carpeta-capturas]
import fs from 'node:fs'
import { chromium } from '../playwright.mjs'
const theme = process.argv[2] || 'dark'
const shots = process.argv[3] || `capturas-tablero-${theme}`
fs.mkdirSync(shots, { recursive: true })
const sdk = fs.readFileSync(new URL('./deska-falso-agentes.js', import.meta.url), 'utf8')
const assert = (cond, msg) => { if (!cond) { console.log('FALLA:', msg); process.exit(1) } }

let rpc = 1
async function mcp(name, args) {
  const r = await fetch(`http://127.0.0.1:${process.env.SIM_PORT || 8000}/mcp`, {
    method: 'POST',
    headers: { 'X-Access-Code': 'demo-1234', 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', 'MCP-Protocol-Version': '2025-06-18' },
    body: JSON.stringify({ jsonrpc: '2.0', id: rpc++, method: 'tools/call', params: { name, arguments: args } }),
  })
  const { result } = await r.json()
  if (result.isError) throw new Error(`${name}: ${result.content[0].text}`)
  return result.structuredContent
}

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 720, height: 620 }, deviceScaleFactor: 2 })
const problems = []
page.on('pageerror', (e) => problems.push(e.message))
page.on('console', (m) => m.type() === 'error' && problems.push(m.text()))
await page.route('**/__deska/sdk.js', (r) => r.fulfill({ contentType: 'text/javascript', body: sdk }))
await page.goto(`http://127.0.0.1:5600/index.html?theme=${theme}`)
await page.evaluate(() => localStorage.clear())
await page.reload()
await page.waitForSelector('h1')
console.log('vacío:', await page.locator('h1').textContent())
await page.screenshot({ path: `${shots}/0-vacio.png` })
const panel = (action, input = {}) => page.evaluate(([a, i]) => window.__agentCall(a, i), [action, input])

// 1. El agente crea el encargo con el MCP.
const task = await mcp('create_task', {
  business_name: 'Consultorio Dra. Ruiz',
  request_text: 'La doctora no viene hoy. Pásalos al jueves en la tarde.',
  kind: 'reschedule',
  goal_summary: 'Mover las citas de hoy al jueves en la tarde',
  agent_instructions: 'La doctora no viene hoy. Ofrece los horarios libres del jueves en la tarde.',
  free_ranges: [{ start: '2026-12-17T16:00:00', end: '2026-12-17T18:00:00' }],
  slot_minutes: 30,
  people: [
    { name: 'Ana López', phone: '33 1234 5678', original_at: '2026-12-11T10:00:00' },
    { name: 'Luis Hernández', phone: '(33) 2345-6789', original_at: '2026-12-11T10:30:00' },
    { name: 'María Gómez', phone: '33 3456 7890', original_at: '2026-12-11T11:00:00' },
    { name: 'Pedro Sánchez', phone: '33 6789 012', original_at: '2026-12-11T11:30:00' },
  ],
})
console.log('create_task:', task.status, 'callable', task.callable_count)

// 2. Lo muestra en el tablero.
const show = {
  task_id: task.id,
  business_name: task.business_name,
  goal_summary: task.goal_summary,
  people: task.people.map((p) => ({
    position: p.position, name: p.name, phone_display: p.phone_display, original_label: p.original_label,
    ...(p.issues.length ? { issue: p.issues[0] } : {}),
  })),
  slots: task.slots.map((s) => s.label).slice(0, 40),
}
let r = await panel('show_task', show)
console.log('show_task →', JSON.stringify(r))
assert(r.result?.ok === true, 'show_task')
r = await panel('read_approval')
console.log('read_approval (antes) →', JSON.stringify(r.result))
assert(r.result.approved === false, 'aún no aprobada')

// Lo que Deska rechaza antes de que llegue a la página.
r = await panel('show_task', { ...show, people: undefined })
console.log('show_task sin people →', JSON.stringify(r))
assert(r.rejected === 'invalid_input', 'entrada inválida')
r = await panel('update_rows', { task_id: '00000000-0000-0000-0000-000000000000', rows: [] })
console.log('update_rows de otro encargo →', JSON.stringify(r.result))
assert(r.result.ok === false && r.result.error === 'not_found', 'otro encargo')

await page.waitForSelector('table')
await page.screenshot({ path: `${shots}/1-por-aprobar.png` })

// 3. La persona quita a Luis y aprueba en el lienzo.
await page.getByRole('checkbox', { name: 'Llamar: Luis Hernández' }).uncheck()
await page.getByRole('button', { name: /Aprobar 2 llamadas/ }).click()
await page.getByRole('button', { name: 'Sí, aprobar' }).waitFor()
await page.screenshot({ path: `${shots}/1b-confirmar.png` })
await page.getByRole('button', { name: 'Sí, aprobar' }).click()
await page.waitForSelector('.notice.good')
await page.screenshot({ path: `${shots}/2-aprobada.png` })
console.log('oferta:', JSON.stringify((await page.evaluate(() => window.__deskaLog)).filter((l) => l[0] === 'offer')))

// 4. El agente lee la aprobación y lanza solo a quien quedó.
r = await panel('read_approval')
console.log('read_approval →', JSON.stringify(r.result))
assert(r.result.approved && r.result.approved_count === 2 && r.result.excluded_positions.join() === '2', 'aprobación')
const ready = await mcp('exclude_people', { task_id: task.id, positions: r.result.excluded_positions })
assert(ready.callable_count === r.result.approved_count, 'el conteo del servidor coincide')
await mcp('start_calls', { task_id: task.id, confirm_count: ready.callable_count })

// 5. Sigue la ronda y llena el tablero.
let cursor = 0, status = 'calling', n = 0, shotLive = false
while (status === 'calling') {
  const u = await mcp('wait_for_updates', { task_id: task.id, after_event: cursor, timeout_s: 10 })
  cursor = u.next_cursor; status = u.status
  r = await panel('update_rows', {
    task_id: task.id,
    task_status: u.status === 'done' || u.status === 'cancelled' ? u.status : 'calling',
    rows: u.people.map((p) => ({ position: p.position, status: p.status, detail: p.new_slot_label || p.outcome_note || '' })),
    summary_line: u.summary_line,
    events: u.events.map((e) => e.text).slice(-20),
  })
  assert(r.result?.ok, 'update_rows ' + JSON.stringify(r))
  console.log('update_rows', ++n, u.status, '|', u.summary_line, '| eventos nuevos:', u.events.length)
  if (n === 1) {
    // Recién lanzadas: «Marcando», sin marcatextos (nadie ha contestado).
    await page.waitForTimeout(300)
    const dialing = await page.locator('.c-label', { hasText: 'Marcando' }).count()
    console.log('marcando sin marca:', dialing, '| amarillas:', await page.locator('.mk.y').count())
    assert(dialing > 0 && (await page.locator('.mk.y').count()) === 0, 'marcando va sin marca')
  }
  // La primera vez que alguien contesta y sigue en llamada: amarillo y «En llamada».
  const talking = u.people.filter((p) => p.status === 'calling' && u.events.some((e) => e.text === `Contestó ${p.name}`))
  if (!shotLive && talking.length) {
    shotLive = true
    await page.waitForTimeout(700)
    console.log('en llamada:', talking.map((p) => p.name).join(', '), '| amarillas:', await page.locator('.mk.y').count())
    assert((await page.locator('.mk.y').count()) >= talking.length, 'quien contestó va en amarillo')
    await page.screenshot({ path: `${shots}/3-en-vivo.png` })
  }
}
await page.waitForTimeout(400)
await page.screenshot({ path: `${shots}/4-resultado.png` })
r = await panel('read_task')
console.log('read_task →', r.result.stage, '|', r.result.summary_line, '|', r.result.people.map((p) => `${p.name}: ${p.status} ${p.detail}`).join('; '))

// 6. Vaciar y deshacer.
r = await panel('clear_task')
assert(r.result.ok, 'clear_task')
await page.getByRole('button', { name: 'Recuperar lo que había' }).click()
await page.waitForSelector('.summary')
console.log('después de deshacer:', await page.locator('h1').textContent())
console.log('títulos:', (await page.evaluate(() => window.__deskaLog)).filter((l) => l[0] === 'title').map((l) => l[1]).join(' → '))
console.log('errores de la página:', problems.length ? problems : 'ninguno')
assert(!problems.length, 'errores en la página')
await browser.close()
