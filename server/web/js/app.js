// Arranque de Ronda, el armazón y el cambio de pantalla. La pantalla sale del
// estado del encargo abierto que manda el servidor, nunca de botones sueltos:
// sin encargo → Nueva; reading o review → Revisar; calling → En vivo; done o
// cancelled → Lista trabajada; read_failed → Nueva con el error arriba.
// La misma página corre en Deska (forma compacta, tema del lienzo) y en la web
// (barra lateral, tema del sistema con botón). Al recargar vuelve al encargo
// guardado en deska.storage.

import { api, setAccessCode } from './api.js'
import { createPoller } from './poller.js'
import { store } from './store.js'
import { T } from './texts.js'
import { clear, h, icon } from './ui.js'
import * as access from './views/access.js'
import * as live from './views/live.js'
import * as newTask from './views/new.js'
import * as result from './views/result.js'
import * as review from './views/review.js'

const SCREEN_OF = { reading: review, review, calling: live, done: result, cancelled: result }

/**
 * Pantalla de un encargo. Si ya se ve «En vivo», ahí se queda al terminar: muestra
 * «Terminamos.» y el tablero completo, y «Ver lista trabajada» lleva al resultado.
 * Detenido con llamadas en curso: sigue «En vivo» hasta que cierren.
 */
function screenOf(task) {
  if (state.screen === live && (task.status === 'done' || task.status === 'cancelled')) return live
  if (task.status === 'cancelled' && task.people.some((p) => p.status === 'calling')) return live
  return SCREEN_OF[task.status]
}
const isWeb = window.deska?.host === 'web'

const root = document.getElementById('app')
const appIn = document.getElementById('appIn')
const side = document.getElementById('side')
const topbar = document.getElementById('topbar')
const sheet = document.getElementById('sheet')
const offline = document.getElementById('offline')
offline.textContent = T.offline
document.documentElement.classList.add(isWeb ? 'is-web' : 'is-deska')

const state = {
  init: null,
  me: null,
  taskId: null,
  task: null,
  events: [],
  cursor: 0,
  generation: 0, // sube al abrir otra ronda: las respuestas viejas se tiran
  screen: null,
  view: {},
  upload: null, // { url, name } de la foto elegida en esta sesión, para «Revisar»
  rounds: [],
  title: '',
}

const poller = createPoller(refresh, {
  fast: () => state.task?.status === 'calling', // «En vivo» sondea cada segundo
  onOffline: (on) => {
    offline.hidden = !on
  },
})

// ---------- Tema ----------

/** Oscuro si el fondo es oscuro: en Deska por el modo o por el token --deska-bg. */
function deskaMode(theme) {
  if (theme?.mode) return theme.mode
  const bg = getComputedStyle(document.documentElement).getPropertyValue('--deska-bg').trim()
  const rgb = bg.match(/\d+(\.\d+)?/g)?.slice(0, 3).map(Number)
  if (!rgb) return 'light'
  const lum = rgb.map((c) => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * lum[0] + 0.7152 * lum[1] + 0.0722 * lum[2] > 0.179 ? 'light' : 'dark'
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = isWeb ? theme?.mode || 'light' : deskaMode(theme)
  paintThemeButton()
}

// ---------- Armazón ----------

function brand(onclick) {
  return h('a', { class: 'brand', href: '#', onclick: (e) => (e.preventDefault(), onclick()) }, T.brand)
}

const themeButton = h('button', {
  class: 'icon-btn', type: 'button',
  onclick: () => deska.setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'),
})
function paintThemeButton() {
  const dark = document.documentElement.dataset.theme === 'dark'
  clear(themeButton, icon(dark ? 'sun' : 'moon'))
  themeButton.setAttribute('aria-label', dark ? T.shell.toLight : T.shell.toDark)
}

const sideList = h('ul', { class: 'rondas' })
const sheetList = h('ul', { class: 'rondas' })
const accountName = h('b')

function buildShell() {
  clear(
    side,
    brand(goHome),
    h('button', { class: 'btn primary new', type: 'button', onclick: () => ctx.goNew() }, icon('plus'), T.shell.newRound),
    h('h2', { class: 'side-h' }, T.shell.rounds),
    sideList,
    h(
      'div',
      { class: 'side-foot' },
      h('div', { class: 'acct' }, accountName, h('button', { type: 'button', onclick: logout }, T.shell.logout)),
      isWeb ? themeButton : null,
    ),
  )
  clear(
    topbar,
    brand(goHome),
    h('button', { class: 'btn ghost sm', type: 'button', onclick: openSheet }, T.shell.rounds),
    h('button', { class: 'btn primary sm', type: 'button', onclick: () => ctx.goNew() }, T.shell.newShort),
  )
  clear(
    sheet,
    h(
      'div',
      { class: 'in', role: 'dialog', 'aria-label': T.shell.rounds },
      h(
        'div',
        { class: 'hd' },
        h('span', { class: 'h2' }, T.shell.rounds),
        h('button', { class: 'icon-btn', type: 'button', 'aria-label': T.shell.close, onclick: closeSheet }, icon('close')),
      ),
      sheetList,
      h('div', { class: 'side-foot' }, h('div', { class: 'acct' }, h('button', { type: 'button', onclick: logout }, T.shell.logout))),
    ),
  )
  sheet.addEventListener('click', (e) => e.target === sheet && closeSheet())
  sheet.addEventListener('keydown', (e) => e.key === 'Escape' && closeSheet())
}

function openSheet() {
  sheet.hidden = false
  document.getElementById('shell').classList.add('sheet-open')
  loadRounds()
  sheet.querySelector('button')?.focus()
}
function closeSheet() {
  sheet.hidden = true
  document.getElementById('shell').classList.remove('sheet-open')
}

/** «Hoy, llamando» o «Vie 11 dic, De 7: 7 avisados.» */
function roundMeta(round) {
  const created = new Date(round.created_at)
  const today = new Date().toDateString() === created.toDateString()
  const when = today
    ? T.shell.today
    : created
        .toLocaleDateString('es-MX', { weekday: 'short', day: 'numeric', month: 'short' })
        .replace(/\./g, '')
        .replace(/^\w/, (c) => c.toUpperCase())
        .replace(/,/g, '')
  const status = T.shell.status[round.status] ?? ''
  if (round.status === 'calling') return [`${when}, `, h('span', { class: 'live' }, status)]
  const detail = (round.status === 'done' || round.status === 'cancelled') && round.summary_line ? round.summary_line : status
  return [`${when}, ${detail}`]
}

function paintRounds() {
  for (const list of [sideList, sheetList]) {
    if (!state.rounds.length) {
      clear(list, h('li', { class: 'rd-empty' }, T.shell.noRounds))
      continue
    }
    clear(
      list,
      state.rounds.map((round) =>
        h(
          'li',
          {},
          h(
            'button',
            {
              class: 'rd', type: 'button', 'aria-current': round.id === state.taskId ? 'true' : null,
              onclick: () => (closeSheet(), ctx.openTask(round.id)),
            },
            h('span', { class: 'rd-t' }, round.request_text || round.goal_summary || T.product),
            h('span', { class: 'rd-m' }, roundMeta(round)),
          ),
        ),
      ),
    )
  }
}

let roundsLoading = null
function loadRounds() {
  roundsLoading ??= api
    .listTasks()
    .then((rounds) => {
      state.rounds = rounds
      paintRounds()
    })
    .catch(() => {})
    .finally(() => (roundsLoading = null))
  return roundsLoading
}

// ---------- Pantallas ----------

function show(screen, params) {
  state.view.destroy?.()
  clear(root)
  state.screen = screen
  appIn.classList.toggle('is-access', screen === access)
  state.view = screen.mount(root, ctx, params) ?? {}
  root.scrollTop = 0
  paintRounds()
}

function setTitle(text) {
  const title = (text || state.init.panel.name).slice(0, 60)
  if (title === state.title) return
  state.title = title
  deska.setTitle(title).catch((err) => console.warn('setTitle falló:', err.code))
}

function goHome() {
  if (state.taskId) return ctx.openTask(state.taskId)
  ctx.goNew()
}

/** Lo que pueden pedir las pantallas. */
const ctx = {
  isWeb,
  get task() {
    return state.task
  },
  get events() {
    return state.events
  },
  get me() {
    return state.me
  },
  async enter(code) {
    setAccessCode(code)
    state.me = await api.me()
    await store.setCode(code)
    accountName.textContent = state.me.label
    await resume()
  },
  async openTask(id, { upload = null } = {}) {
    poller.stop()
    if (upload !== null || id !== state.taskId) {
      if (state.upload && state.upload !== upload) URL.revokeObjectURL(state.upload.url)
      state.upload = upload
    }
    // screen en null: la pantalla del encargo se monta de nuevo aunque sea la misma.
    Object.assign(state, { taskId: id, task: null, events: [], cursor: 0, screen: null, generation: state.generation + 1 })
    await store.setOpenTask(id)
    await refresh().catch((err) => showError(err))
    loadRounds()
  },
  /** Pinta un encargo que acaba de regresar el servidor (respuesta de un PUT, PATCH o POST). */
  showTask: applyTask,
  /** Nueva ronda; tras una lectura fallida, con el error arriba y el pedido ya escrito. */
  goNew(error = '', draft = '') {
    poller.stop()
    closeSheet()
    Object.assign(state, { taskId: null, task: null, events: [], cursor: 0, generation: state.generation + 1 })
    store.setOpenTask(null)
    setTitle('')
    show(newTask, { error, draft })
  },
  /** La foto elegida en esta sesión para el encargo abierto ({ url, name } o null). */
  get upload() {
    return state.upload
  },
  roundsChanged: loadRounds,
}

async function refresh() {
  if (!state.taskId) return
  const generation = state.generation
  try {
    const task = await api.getTask(state.taskId, state.cursor)
    if (generation !== state.generation) return // se abrió otra cosa mientras llegaba
    applyTask(task)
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

  if (task.status === 'read_failed') return ctx.goNew(task.read_notes.join(' '), task.request_text)

  const screen = screenOf(task)
  if (screen !== state.screen) show(screen)
  else state.view.update?.(task, fresh)

  // Se sondea mientras algo puede cambiar solo: leyendo, llamando, o llamadas
  // que siguen en curso después de detener.
  const moving = task.status === 'reading' || task.status === 'calling' || task.people.some((p) => p.status === 'calling')
  if (moving) poller.start()
  else poller.stop()

  setTitle(task.request_text || task.business_name)
  if (before && before !== task.status) loadRounds()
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
  closeSheet()
  setTitle('')
  show(access)
}

async function logout() {
  poller.stop()
  setAccessCode(null)
  await store.setCode(null)
  await store.setOpenTask(null)
  Object.assign(state, { taskId: null, task: null, events: [], cursor: 0, rounds: [], me: null })
  showAccess()
}

function showError(err) {
  poller.stop()
  show({
    mount(el) {
      el.append(
        h(
          'section',
          { class: 'scr' },
          h('p', { class: 'err', role: 'alert' }, err.message),
          h('div', { class: 'actions' }, h('button', { class: 'btn primary', type: 'button', onclick: boot }, T.retry)),
        ),
      )
    },
  })
}

async function resume() {
  loadRounds()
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
    state.me = await api.me()
    accountName.textContent = state.me.label
    await resume()
  } catch (err) {
    if (err.status === 401) return showAccess()
    showError(err)
  }
}

state.init = await deska.ready()
applyTheme(state.init.theme)
// Deska avisa el cambio de tema con el evento «theme»; si esta versión no lo tiene,
// se vuelve a revisar el token --deska-bg cada vez que el panel vuelve a verse.
try {
  deska.on('theme', applyTheme)
} catch (err) {
  console.warn('sin evento de tema:', err.code)
}
deska.on('visibility', ({ visible }) => visible && applyTheme(deska.theme ?? (isWeb ? state.init.theme : null)))
buildShell()
boot()
