// Arranque del panel y cambio de pantalla. La pantalla sale del estado del
// encargo abierto que manda el servidor, nunca de botones sueltos:
// sin encargo → Nuevo; reading → Leyendo; review → Revisar; calling → En vivo;
// done o cancelled → Resultado; read_failed → Nuevo con el error arriba.
// Al recargar, vuelve al encargo guardado en deska.storage.

import { api, setAccessCode } from './api.js'
import { createPoller } from './poller.js'
import { store } from './store.js'
import { T } from './texts.js'
import { clear, h } from './ui.js'
import * as access from './views/access.js'
import * as live from './views/live.js'
import * as newTask from './views/new.js'
import * as reading from './views/reading.js'
import * as result from './views/result.js'
import * as review from './views/review.js'

const SCREEN_OF = { reading, review, calling: live, done: result, cancelled: result }

const root = document.getElementById('app')
const offline = document.getElementById('offline')
offline.textContent = T.offline

const state = {
  init: null,
  taskId: null,
  task: null,
  events: [],
  cursor: 0,
  screen: null,
  view: {},
  preview: null,
  title: '',
}

const poller = createPoller(refresh, {
  onOffline: (on) => {
    offline.hidden = !on
  },
})

function show(screen, params) {
  state.view.destroy?.()
  clear(root)
  state.screen = screen
  state.view = screen.mount(root, ctx, params) ?? {}
  root.scrollTop = 0
}

function setTitle(text) {
  const title = (text || state.init.panel.name).slice(0, 60)
  if (title === state.title) return
  state.title = title
  deska.setTitle(title).catch((err) => console.warn('setTitle falló:', err.code))
}

/** Lo que pueden pedir las pantallas. */
const ctx = {
  get task() {
    return state.task
  },
  get events() {
    return state.events
  },
  async enter(code) {
    setAccessCode(code)
    await api.me()
    await store.setCode(code)
    await resume()
  },
  async openTask(id, { preview = null } = {}) {
    poller.stop()
    Object.assign(state, { taskId: id, task: null, events: [], cursor: 0, preview })
    await store.setOpenTask(id)
    await refresh().catch((err) => showError(err))
  },
  showTask: applyTask,
  goNew(error = '') {
    poller.stop()
    Object.assign(state, { taskId: null, task: null, events: [], cursor: 0 })
    store.setOpenTask(null)
    setTitle('')
    show(newTask, { error })
  },
  takePreview() {
    const preview = state.preview
    state.preview = null
    return preview
  },
}

async function refresh() {
  if (!state.taskId) return
  try {
    applyTask(await api.getTask(state.taskId, state.cursor))
  } catch (err) {
    if (err.status === 404) return ctx.goNew()
    if (err.status === 401) return showAccess()
    throw err
  }
}

function applyTask(task) {
  if (task.id !== state.taskId) return // llegó tarde, de un encargo que ya se cerró
  const fresh = task.events.filter((e) => e.id > state.cursor)
  if (fresh.length) {
    state.events.push(...fresh)
    state.cursor = fresh.at(-1).id
  }
  const before = state.task?.status
  state.task = task

  if (task.status === 'read_failed') return ctx.goNew(task.read_notes.join(' '))

  const screen = SCREEN_OF[task.status]
  if (screen !== state.screen) show(screen)
  else state.view.update?.(task, fresh)

  // Se sondea mientras algo puede cambiar solo: leyendo, llamando, o llamadas
  // que siguen en curso después de detener.
  const moving = task.status === 'reading' || task.status === 'calling' || task.people.some((p) => p.status === 'calling')
  if (moving) poller.start()
  else poller.stop()

  setTitle(`${T.taskStatus[task.status] ?? ''}${task.business_name ? ` · ${task.business_name}` : ''}`)
  if (before === 'calling' && task.status === 'done') notifyDone(task)
}

function notifyDone(task) {
  if (!state.init.permissions.includes('notify')) return
  deska
    .notify({ title: T.result.notifyTitle, body: task.summary_line.slice(0, 240) || null })
    .catch((err) => console.warn('notify falló:', err.code))
}

function showAccess() {
  poller.stop()
  setTitle('')
  show(access)
}

function showError(err) {
  poller.stop()
  show({
    mount(el) {
      el.append(
        h(
          'section',
          { class: 'screen narrow' },
          h('p', { class: 'notice bad' }, err.message),
          h('div', { class: 'actions' }, h('button', { class: 'button', type: 'button', onclick: boot }, T.retry)),
        ),
      )
    },
  })
}

async function resume() {
  const openId = await store.getOpenTask()
  if (!openId) return ctx.goNew()
  state.taskId = openId
  await refresh()
}

async function boot() {
  try {
    const code = await store.getCode()
    if (!code) return showAccess()
    setAccessCode(code)
    await api.me()
    await resume()
  } catch (err) {
    if (err.status === 401) return showAccess()
    showError(err)
  }
}

state.init = await deska.ready()
boot()
