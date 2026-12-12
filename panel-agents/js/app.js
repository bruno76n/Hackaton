// Arranque del panel «Ronda para agentes». Responde las acciones del agente
// (deska.on('agent.action') se registra antes de deska.ready(), porque Deska
// puede abrir la página oculta justo para responder una llamada que espera) y
// pinta el tablero cuando alguien lo ve. Sin el permiso de agente el panel
// sigue funcionando: muestra el tablero vacío con un aviso, y nada truena.

import { callablePeople, createBoard } from './board.js'
import { T } from './texts.js'
import { clear } from './ui.js'
import { render } from './views.js'

const READS = new Set(['read_approval', 'read_task'])

// Tema de Ronda v2 (claro u oscuro) según el de Deska: por el modo que da Deska
// o, si no lo da, por qué tan oscuro es el token --deska-bg.
function themeOf(theme) {
  if (theme?.mode === 'dark' || theme?.mode === 'light') return theme.mode
  const bg = getComputedStyle(document.documentElement).getPropertyValue('--deska-bg')
  const rgb = bg.match(/\d+(\.\d+)?/g)?.slice(0, 3).map(Number)
  if (!rgb || rgb.length < 3) return 'light'
  return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2] < 128 ? 'dark' : 'light'
}
const applyTheme = (theme) => (document.documentElement.dataset.theme = themeOf(theme))
applyTheme()

const root = document.getElementById('app')
const mcpOff = document.getElementById('mcp-off')
mcpOff.textContent = T.mcpOff

let init = null
let offered = false
let title = ''

const board = createBoard(deska.storage, paint)

deska.on('agent.action', async ({ callId, action, input }) => {
  let result
  try {
    result = await board.run(action, input)
  } catch (err) {
    console.warn('La acción falló:', action, err)
    // Una lectura no tiene forma de decir «falló»: sin respuesta, Deska le avisa
    // al agente que el panel no respondió.
    if (READS.has(action)) return
    result = { ok: false, error: 'failed' }
  }
  await deska.agent.respond(callId, result).catch((err) => console.warn('No se pudo responder:', action, err.code))
})

// 1 mientras la persona permite el MCP del panel, 0 si lo apagó. Solo se avisa con 0.
deska.on('agent.connected', ({ tasks }) => {
  mcpOff.hidden = tasks > 0
})

// Otra copia del panel cambió el tablero.
deska.on('storage', ({ key }) => {
  if (key === 'board' || key === 'previous') board.load().then(paint)
})

/** Lo que pueden pedir las pantallas. */
const ctx = {
  get hasPrevious() {
    return board.hasPrevious
  },
  get offered() {
    return offered
  },
  get permissionOff() {
    return !init.permissions.includes('agent')
  },
  toggle: (position) => board.toggle(position),
  undo: () => board.undo().then(paint),
  unapprove: () => board.unapprove(),
  async approve() {
    const approved = await board.approve()
    if (approved.stage !== 'approved') return
    // También como mensaje que la persona puede mandar a la tarea, para los
    // agentes que leen el panel hasta su siguiente turno.
    const text = T.approved.offerText(approved.task_id, callablePeople(approved).length, approved.excluded)
    offered = await deska.agent.offer({ text }).catch(() => false)
    paint(board.current)
  },
}

function paint(current) {
  // Mientras Deska no conoce la página, o si la abrió oculta para responder, nadie la ve.
  if (!init || init.place === 'connector') return
  if (offered && current.stage !== 'approved') {
    offered = false
    deska.agent.offer({ text: '' }).catch(() => {})
  }
  const scroll = root.scrollTop
  clear(root, render(current, ctx))
  root.scrollTop = scroll
  setTitle(current)
}

function setTitle(current) {
  const text = (
    current.stage === 'empty'
      ? init.panel.name
      : `${T.titles[current.stage]}${current.business_name ? `, ${current.business_name}` : ''}`
  ).slice(0, 60)
  if (text === title) return
  title = text
  deska.setTitle(text).catch((err) => console.warn('setTitle falló:', err.code))
}

init = await deska.ready()
applyTheme(init.theme)
// Si esta versión de Deska no tiene el evento «theme», se vuelve a revisar el
// token --deska-bg cada vez que el panel vuelve a verse.
try {
  deska.on('theme', applyTheme)
} catch {}
deska.on('visibility', ({ visible }) => visible && applyTheme(deska.theme))
paint(await board.load())
