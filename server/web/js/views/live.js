// Pantalla «En vivo» (docs/32-diseno.md): el pedido como título, la línea de
// estado con «Detener llamadas», la lista de quienes se llaman (marcatextos,
// onda, cronómetro y la última línea de cada persona), el tablero de horarios y
// quiénes no se llaman. Todo sale del sondeo; cada fila se actualiza en su lugar
// para que los barridos de marcatextos se vean.

import { api } from '../api.js'
import { T } from '../texts.js'
import { animateWaves, clear, clock, confirmInline, h, initials, markOf, marked, reducedMotion, setMark, shortName, wave } from '../ui.js'

const OPEN = new Set(['queued', 'calling'])

/** Estado de la fila: 'queued' en cola, 'ring' marcando, 'talk' en llamada o 'fin' cerrada. */
function rowState(person) {
  if (person.status === 'queued') return 'queued'
  if (person.status === 'calling') return person.call_started_at ? 'talk' : 'ring'
  return 'fin'
}

const LABEL = { queued: T.live.state.queued, ring: T.live.state.dialing, talk: T.live.state.talking, fin: '' }

export function mount(root, ctx) {
  const statusText = h('p', { 'aria-live': 'polite' })
  const error = h('p', { class: 'err', role: 'alert' })
  const stopButton = h('button', { class: 'btn ghost', type: 'button', onclick: stop }, T.live.stop)
  const seeButton = h('button', { class: 'btn primary', type: 'button', onclick: () => ctx.openTask(ctx.task.id) }, T.live.seeList)
  const statusBar = h('div', { class: 'live-st' }, statusText, stopButton)
  const calls = h('ol', { class: 'calls' })
  const grid = h('div', { class: 'live-grid' }, calls)
  const skipped = h('p', { class: 'skipped' })
  const rows = new Map() // id de persona → piezas de su fila
  const slots = new Map() // id de horario → celda del tablero
  let board = null

  async function stop() {
    const ok = await confirmInline(stopButton, { text: T.live.stopAsk, yes: T.live.stopYes, no: T.live.stopNo })
    if (!ok) return
    stopButton.disabled = true
    error.textContent = ''
    try {
      ctx.showTask(await api.cancel(ctx.task.id))
    } catch (err) {
      error.textContent = err.message ?? T.errors.server
      stopButton.disabled = false
    }
  }

  // ---------- Filas ----------

  function makeRow(person) {
    const host = marked(person.name)
    const row = {
      li: h('li', { class: 'call', 'data-st': 'queued' }),
      host,
      label: h('span', { class: 'c-label' }),
      time: h('span', { class: 'c-time' }, '0:00'),
      line: h('p', { class: 'c-line' }),
      res: h('div', { class: 'c-res' }),
      startedAt: null,
    }
    row.li.append(
      h('div', { class: 'c-name' }, host, h('span', { class: 'ph' }, person.phone_display)),
      h('div', { class: 'c-state' }, wave(), row.label, row.time),
      row.line,
      row.res,
    )
    return row
  }

  function paintRow(row, person, events, instant) {
    const st = rowState(person)
    row.li.dataset.st = st
    row.li.classList.toggle('fin', st === 'fin')
    row.label.textContent = LABEL[st]
    row.startedAt = st === 'talk' ? Date.parse(person.call_started_at) : null
    tick(row)
    setMark(row.host, markOf(person), { instant })

    const last = events.findLast((e) => e.person_id === person.id)
    if (last && row.line.dataset.event !== String(last.id)) {
      row.line.dataset.event = last.id
      clear(row.line, ...boldFirstName(last.text, person.name))
    }

    if (st === 'fin') {
      // La duración no se parte en dos renglones.
      const lasted = person.duration_s ? h('span', { class: 'c-dur' }, T.live.duration(person.duration_s)) : null
      const note = person.outcome_note && lasted ? `${person.outcome_note}, ` : person.outcome_note
      clear(row.res, person.new_slot_label || person.status_label, note || lasted ? h('small', {}, note, lasted) : null)
    } else clear(row.res)
  }

  /** Avanza el cronómetro de una fila en llamada. */
  function tick(row) {
    if (row.startedAt) row.time.textContent = clock((Date.now() - row.startedAt) / 1000)
  }

  // ---------- Tablero ----------

  function makeBoard(task) {
    const days = [...new Set(task.slots.map((s) => s.day_label))]
    const bgrid = h('div', { class: 'bgrid', style: `grid-template-columns:repeat(${days.length},minmax(0,1fr))` })
    days.forEach((day, col) => {
      bgrid.append(h('div', { class: 'dh', style: `grid-column:${col + 1};grid-row:1` }, day))
      task.slots
        .filter((s) => s.day_label === day)
        .forEach((s, i) => {
          const who = h('span', { class: 'who-s' })
          const cell = h('div', { class: 'slot', style: `grid-column:${col + 1};grid-row:${i + 2}` }, h('span', { class: 't' }, s.time_label), who)
          slots.set(s.id, { cell, who })
        })
    })
    bgrid.append(...[...slots.values()].map((s) => s.cell))
    return h('aside', { class: 'board', 'aria-label': T.live.board }, h('h2', { class: 'h2' }, T.live.board), bgrid, h('p', { class: 'fine' }, T.live.boardHint))
  }

  function paintBoard(task) {
    for (const s of task.slots) {
      const slot = slots.get(s.id)
      if (!slot) continue
      slot.cell.classList.toggle('held', s.status === 'held')
      slot.cell.classList.toggle('taken', s.status === 'taken')
      slot.who.textContent = s.status === 'held' ? initials(s.person_name ?? '') : s.status === 'taken' ? shortName(s.person_name ?? '') : ''
    }
  }

  /** Alguien pidió un horario ya apartado: la celda parpadea en rosa (la coordinación se ve). */
  function flashBusy(event) {
    const text = event.text.toLowerCase()
    const s = ctx.task.slots.find((x) => text.includes(`${x.day_label.toLowerCase()}, ${x.time_label}`))
    const slot = s && slots.get(s.id)
    if (!slot || reducedMotion()) return
    slot.cell.classList.remove('nope')
    void slot.cell.offsetWidth // reinicia la animación si vuelve a pasar
    slot.cell.classList.add('nope')
  }

  // ---------- Línea de estado ----------

  function paintStatus(task, called) {
    const talking = called.filter((p) => rowState(p) === 'talk').length
    const finished = called.filter((p) => rowState(p) === 'fin').length
    const over = task.status === 'done' || task.status === 'cancelled' || !called.some((p) => OPEN.has(p.status))
    if (over) {
      statusText.textContent = task.status === 'cancelled' ? T.live.stopped : `${T.live.done} ${task.summary_line}`.trim()
      if (stopButton.isConnected) stopButton.replaceWith(seeButton)
      else if (!seeButton.isConnected) statusBar.querySelector('.ask')?.replaceWith(seeButton)
      return
    }
    // Los números son nuestros: el HTML de T.live solo trae <b>.
    if (talking) statusText.innerHTML = T.live.talking(talking, finished, called.length)
    else if (finished) statusText.innerHTML = T.live.progress(finished, called.length)
    else statusText.innerHTML = T.live.dialing(called.length)
  }

  // ---------- Todo junto ----------

  function paint(task, instant = false) {
    const called = task.people.filter((p) => p.status !== 'excluded')
    for (const person of called) {
      let row = rows.get(person.id)
      if (!row) {
        row = makeRow(person)
        rows.set(person.id, row)
        calls.append(row.li)
      }
      paintRow(row, person, ctx.events, instant)
    }
    if (board) paintBoard(task)
    paintStatus(task, called)
    paintSkipped(skipped, task.people.filter((p) => p.status === 'excluded'))
  }

  if (ctx.task.slots.length) {
    board = makeBoard(ctx.task)
    grid.append(board)
  }
  paint(ctx.task, true)

  root.append(
    h(
      'section',
      { class: 'scr live' },
      h('h1', { class: 'h1 req-title' }, ctx.task.request_text),
      statusBar,
      error,
      grid,
      skipped,
    ),
  )

  const stopWaves = animateWaves(calls)
  const timer = setInterval(() => rows.forEach(tick), 1000)

  return {
    update(task, fresh = []) {
      paint(task)
      fresh.filter((e) => e.kind === 'slot_busy').forEach(flashBusy)
    },
    destroy() {
      clearInterval(timer)
      stopWaves()
    },
  }
}

/** El texto del evento con la primera aparición del primer nombre en negritas. */
function boldFirstName(text, name) {
  // El nombre completo si viene; si no, el primer nombre.
  const full = name.trim()
  const first = full.split(/\s+/)[0]
  const who = full && text.includes(full) ? full : first
  const at = who ? text.indexOf(who) : -1
  if (at < 0) return [text]
  return [text.slice(0, at), h('b', {}, who), text.slice(at + who.length)]
}

/** «No llamamos a Pedro ni a Diego porque …» para quienes no se llaman. */
function paintSkipped(el, people) {
  el.hidden = !people.length
  if (!people.length) return clear(el)
  const names = people.map((p) => p.name)
  const list = names.length > 1 ? `${names.slice(0, -1).join(', ')} ni a ${names.at(-1)}` : names[0]
  const issues = new Set(people.map((p) => (p.issues[0] === 'invalid_phone' && !p.phone_raw ? 'no_phone' : p.issues[0] ?? 'removed')))
  const shared = issues.size === 1 ? [...issues][0] : null
  const reason = (T.live.skippedBecause[shared] ?? T.live.skippedReason)(people.length)
  el.textContent = T.live.skipped(list, reason, people.length)
}
