// Las pantallas del tablero, una por etapa: vacío, «Por aprobar», «Aprobada»
// y la lista en vivo (que también es el resultado). Cada una se pinta completa
// desde el tablero guardado; aquí no se guarda nada, solo se llama a lo que
// manda `ctx` (quitar, aprobar, deshacer). El lenguaje visual es el de Ronda v2
// (docs/32-diseno.md): filas con renglones y el marcatextos según el estado.

import { callablePeople } from './board.js'
import { T } from './texts.js'
import { confirmInline, h, markOf, marked, setMark, tickBox, wave } from './ui.js'

const NO_ANSWER = new Set(['no_answer', 'voicemail'])
const PENDING = new Set(['queued', 'calling', 'excluded'])

/** Marcas de la última pintura, para que el marcatextos barra solo en las filas que cambiaron. */
let lastMark = new Map()

/**
 * Si la persona en llamada ya contestó. El tablero no guarda la hora en que
 * contestó (sus esquemas no cambian), pero el servidor manda el aviso
 * «Contestó <nombre>» (messages.ev_answered) y el agente lo copia en `events`.
 * Sin ese aviso la fila dice «Marcando» y va sin marca, como en el panel «Ronda».
 */
function answered(p, board) {
  return p.status === 'calling' && board.events.includes(`Contestó ${(p.name || '').trim() || 'Sin nombre'}`)
}

function markFor(p, board) {
  return markOf({ ...p, answered: answered(p, board) }, board.excluded)
}

export function render(board, ctx) {
  const screen =
    board.stage === 'empty' ? empty(ctx)
      : board.stage === 'review' ? review(board, ctx)
        : board.stage === 'approved' ? approved(board, ctx)
          : live(board)
  lastMark = new Map(board.people.map((p) => [p.position, markFor(p, board)]))
  return screen
}

function empty(ctx) {
  return h(
    'section',
    { class: 'screen narrow' },
    h('h1', { class: 'h1' }, T.empty.title),
    ctx.permissionOff ? h('p', { class: 'notice warn' }, T.noPermission) : null,
    h('p', { class: 'lead' }, T.empty.lead),
    h('p', { class: 'fine example' }, T.empty.example),
    ctx.hasPrevious
      ? h('div', { class: 'actions' }, h('button', { class: 'btn ghost', type: 'button', onclick: ctx.undo }, T.empty.undo))
      : null,
  )
}

function heading(title, board) {
  return h(
    'header',
    { class: 'title' },
    h('h1', { class: 'h1' }, title),
    board.business_name || board.goal_summary
      ? h(
          'p',
          { class: 'lead' },
          board.business_name ? h('b', {}, board.business_name) : null,
          board.business_name && board.goal_summary ? '. ' : null,
          board.goal_summary,
        )
      : null,
  )
}

/** El nombre con su marca; si el estado cambió desde la última pintura, el color nuevo barre. */
function nameOf(p, board) {
  const mark = markFor(p, board)
  const before = lastMark.get(p.position)
  if (before === undefined || before === mark) return marked(p.name || '—', mark)
  const host = marked(p.name || '—', before)
  setMark(host, mark)
  return host
}

function review(board, ctx) {
  const n = callablePeople(board).length

  async function approve(e) {
    const ok = await confirmInline(e.currentTarget, { text: T.review.confirm(n), yes: T.review.confirmYes, no: T.review.confirmNo })
    if (ok) ctx.approve()
  }

  const rows = board.people.map((p) => {
    const issue = p.issue ? T.review.issues[p.issue] ?? p.issue : ''
    const left = Boolean(issue) || board.excluded.includes(p.position)
    return h(
      'tr',
      { class: left ? 'off' : '' },
      h(
        'td',
        { class: 'col-check' },
        tickBox({
          checked: !left,
          disabled: Boolean(issue),
          'aria-label': `${T.review.columns.include}: ${p.name}`,
          onchange: () => ctx.toggle(p.position),
        }),
      ),
      h(
        'td',
        { class: 'col-name' },
        marked(p.name || '—', issue ? '' : markOf(p, board.excluded)),
        issue ? h('span', { class: 'issue' }, marked(issue, 'p', { className: 'why' })) : null,
      ),
      h('td', { class: 'col-at' }, p.original_label),
      h('td', { class: 'col-ph' }, p.phone_display),
    )
  })

  return h(
    'section',
    { class: 'screen' },
    heading(T.review.title, board),
    h('p', { class: 'fine' }, T.review.lead),
    h(
      'table',
      { class: 'plist' },
      h(
        'thead',
        {},
        h(
          'tr',
          {},
          h('th', { class: 'col-check' }, h('span', { class: 'visually-hidden' }, T.review.columns.include)),
          h('th', {}, T.review.columns.name),
          h('th', { class: 'col-at' }, T.review.columns.at),
          h('th', { class: 'col-ph' }, T.review.columns.phone),
        ),
      ),
      h('tbody', {}, rows),
    ),
    board.slots.length
      ? h(
          'section',
          { class: 'block' },
          h('h2', { class: 'h2' }, T.review.slots),
          h('ul', { class: 'chips' }, board.slots.map((label) => h('li', { class: 'chip' }, label))),
        )
      : null,
    h(
      'div',
      { class: 'bar' },
      ctx.hasPrevious ? h('button', { class: 'btn ghost', type: 'button', onclick: ctx.undo }, T.undo) : null,
      h('button', { class: 'btn primary', type: 'button', disabled: n === 0, onclick: approve }, T.review.approve(n)),
    ),
  )
}

function approved(board, ctx) {
  const n = callablePeople(board).length
  return h(
    'section',
    { class: 'screen' },
    heading(T.approved.title, board),
    h('p', { class: 'notice good' }, T.approved.lead(n), ctx.offered ? h('span', { class: 'hint' }, T.approved.offered) : null),
    peopleList(callablePeople(board), board),
    h('div', { class: 'actions' }, h('button', { class: 'btn ghost', type: 'button', onclick: ctx.unapprove }, T.approved.undo)),
  )
}

function live(board) {
  const count = (statuses) => board.people.filter((p) => statuses(p.status)).length
  const talking = board.people.filter((p) => answered(p, board)).length
  const dialing = count((s) => s === 'calling') - talking
  const noAnswer = count((s) => NO_ANSWER.has(s))
  const finished = count((s) => !PENDING.has(s) && !NO_ANSWER.has(s))
  const waiting = count((s) => s === 'queued')
  const title = board.stage === 'done' ? T.live.done : board.stage === 'cancelled' ? T.live.cancelled : T.live.title
  const shown = board.people.filter((p) => p.status !== 'excluded')
  const skipped = board.people.filter((p) => p.status === 'excluded').map((p) => p.name || '—')
  const tally = [
    dialing ? T.live.dialing(dialing) : null,
    talking ? T.live.talking(talking) : null,
    finished || !(dialing || talking || noAnswer || waiting) ? T.live.finished(finished) : null,
    noAnswer ? T.live.noAnswer(noAnswer) : null,
    waiting ? T.live.waiting(waiting) : null,
  ].filter(Boolean)

  return h(
    'section',
    { class: 'screen' },
    heading(title, board),
    board.summary_line ? h('p', { class: 'summary' }, board.summary_line) : null,
    h('p', { class: 'tally' }, `${tally.join(', ')}.`),
    peopleList(shown, board),
    skipped.length ? h('p', { class: 'fine' }, T.live.skipped(skipped)) : null,
    board.events.length ? h('h2', { class: 'h2 events-h' }, T.live.events) : null,
    board.events.length ? h('ol', { class: 'events' }, board.events.map((text) => h('li', {}, text))) : null,
  )
}

function peopleList(people, board) {
  return h(
    'ul',
    { class: 'calls' },
    people.map((p) => {
      const label = p.status === 'calling' ? (answered(p, board) ? T.live.talkingRow : T.live.dialingRow) : T.status[p.status] ?? p.status
      return h(
        'li',
        { class: `call${PENDING.has(p.status) ? '' : ' fin'}`, 'data-st': p.status },
        h('div', { class: 'c-name' }, nameOf(p, board), h('span', { class: 'ph' }, p.phone_display)),
        p.status === 'calling'
          ? h('div', { class: 'c-state' }, wave(), h('span', { class: 'c-label' }, label))
          : h('div', { class: 'c-res' }, label, p.detail ? h('small', {}, p.detail) : null),
        p.status === 'calling' && p.detail ? h('p', { class: 'c-line' }, p.detail) : null,
      )
    }),
  )
}
