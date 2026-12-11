// Las pantallas del tablero, una por etapa: vacío, «Por aprobar», «Aprobada»
// y la lista en vivo (que también es el resultado). Cada una se pinta completa
// desde el tablero guardado; aquí no se guarda nada, solo se llama a lo que
// manda `ctx` (quitar, aprobar, deshacer).

import { callablePeople } from './board.js'
import { T } from './texts.js'
import { confirmDialog, h, pill } from './ui.js'

const NO_ANSWER = new Set(['no_answer', 'voicemail'])
const PENDING = new Set(['queued', 'calling', 'excluded'])

/** Estados de la última pintura, para animar solo las filas que cambiaron. */
let lastStatus = new Map()

export function render(board, ctx) {
  const screen =
    board.stage === 'empty' ? empty(ctx)
      : board.stage === 'review' ? review(board, ctx)
        : board.stage === 'approved' ? approved(board, ctx)
          : live(board)
  lastStatus = new Map(board.people.map((p) => [p.position, p.status]))
  return screen
}

function empty(ctx) {
  return h(
    'section',
    { class: 'screen narrow' },
    h('h1', {}, T.empty.title),
    ctx.permissionOff ? h('p', { class: 'notice warn' }, T.noPermission) : null,
    h('p', { class: 'lead' }, T.empty.lead),
    h('p', { class: 'muted' }, T.empty.example),
    ctx.hasPrevious
      ? h('div', { class: 'actions start' }, h('button', { class: 'button', type: 'button', onclick: ctx.undo }, T.empty.undo))
      : null,
  )
}

function heading(title, board) {
  return h(
    'div',
    { class: 'title-row' },
    h('h1', {}, title),
    h('span', { class: 'muted' }, [board.business_name, board.goal_summary].filter(Boolean).join(' · ')),
  )
}

function review(board, ctx) {
  const n = callablePeople(board).length

  async function approve() {
    const ok = await confirmDialog({ text: T.review.confirm(n), yes: T.review.confirmYes, no: T.review.confirmNo })
    if (ok) ctx.approve()
  }

  const rows = board.people.map((p) => {
    const issue = p.issue ? T.review.issues[p.issue] ?? p.issue : ''
    const left = Boolean(issue) || board.excluded.includes(p.position)
    return h(
      'tr',
      { class: left ? 'left-out' : '' },
      h(
        'td',
        { class: 'col-check' },
        h('input', {
          type: 'checkbox',
          checked: !left,
          disabled: Boolean(issue),
          'aria-label': `${T.review.columns.include}: ${p.name}`,
          onchange: () => ctx.toggle(p.position),
        }),
      ),
      h('td', {}, h('span', { class: 'cell-name' }, p.name || '—'), issue ? h('span', { class: 'issue' }, issue) : null),
      h('td', {}, p.phone_display),
      h('td', { class: 'muted' }, p.original_label),
    )
  })

  return h(
    'section',
    { class: 'screen' },
    heading(T.review.title, board),
    h('p', { class: 'lead' }, T.review.lead),
    h(
      'table',
      { class: 'table' },
      h(
        'thead',
        {},
        h(
          'tr',
          {},
          h('th', { class: 'col-check' }, T.review.columns.include),
          h('th', {}, T.review.columns.name),
          h('th', {}, T.review.columns.phone),
          h('th', {}, T.review.columns.at),
        ),
      ),
      h('tbody', {}, rows),
    ),
    board.slots.length
      ? h(
          'section',
          { class: 'block' },
          h('h2', {}, T.review.slots),
          h('ul', { class: 'slots' }, board.slots.map((label) => h('li', { class: 'slot' }, label))),
        )
      : null,
    h(
      'div',
      { class: 'actions spread' },
      ctx.hasPrevious ? h('button', { class: 'button quiet', type: 'button', onclick: ctx.undo }, T.undo) : h('span'),
      h('button', { class: 'button primary', type: 'button', disabled: n === 0, onclick: approve }, T.review.approve(n)),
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
    peopleList(callablePeople(board)),
    h(
      'div',
      { class: 'actions start' },
      h('button', { class: 'button quiet', type: 'button', onclick: ctx.unapprove }, T.approved.undo),
    ),
  )
}

function live(board) {
  const count = (statuses) => board.people.filter((p) => statuses(p.status)).length
  const calling = count((s) => s === 'calling')
  const noAnswer = count((s) => NO_ANSWER.has(s))
  const finished = count((s) => !PENDING.has(s) && !NO_ANSWER.has(s))
  const waiting = count((s) => s === 'queued')
  const title = board.stage === 'done' ? T.live.done : board.stage === 'cancelled' ? T.live.cancelled : T.live.title
  const shown = board.people.filter((p) => p.status !== 'excluded')

  return h(
    'section',
    { class: 'screen' },
    heading(title, board),
    board.summary_line ? h('p', { class: 'summary' }, board.summary_line) : null,
    h(
      'div',
      { class: 'counters' },
      board.stage === 'calling' ? counter(T.live.calling(calling), 'active') : null,
      counter(T.live.finished(finished), 'good'),
      counter(T.live.noAnswer(noAnswer), 'warn'),
      waiting ? counter(T.live.waiting(waiting), 'idle') : null,
    ),
    peopleList(shown),
    board.events.length ? h('h2', {}, T.live.events) : null,
    board.events.length ? h('ol', { class: 'events' }, board.events.map((text) => h('li', {}, text))) : null,
  )
}

function peopleList(people) {
  return h(
    'ul',
    { class: 'people' },
    people.map((p) => {
      const changed = lastStatus.size > 0 && lastStatus.get(p.position) !== p.status
      return h(
        'li',
        { class: `person ${p.status}${changed ? ' enter' : ''}` },
        h(
          'div',
          { class: 'person-main' },
          h('span', { class: 'person-name' }, p.name || '—'),
          h('span', { class: 'person-phone' }, p.phone_display),
        ),
        pill(p.status, T.status[p.status] ?? p.status),
        h('span', { class: 'person-outcome' }, p.detail),
      )
    }),
  )
}

function counter(text, tone) {
  return h('span', { class: `counter ${tone}` }, text)
}
