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
      : `${T.titles[current.stage]}${current.business_name ? ` · ${current.business_name}` : ''}`
  ).slice(0, 60)
  if (text === title) return
  title = text
  deska.setTitle(text).catch((err) => console.warn('setTitle falló:', err.code))
}

init = await deska.ready()
paint(await board.load())
