// Pantalla «En vivo»: contadores, la lista con la pastilla de cada persona y
// lo que se acordó, y la línea de eventos (lo más nuevo arriba). Todo viene
// del sondeo; aquí solo se pinta. «Detener las que faltan» cancela el resto.

import { api } from '../api.js'
import { T } from '../texts.js'
import { clear, confirmDialog, h, personRow } from '../ui.js'

const NO_ANSWER = new Set(['no_answer', 'voicemail'])
const PENDING = new Set(['queued', 'calling', 'excluded'])

export function mount(root, ctx) {
  const counters = h('div', { class: 'counters' })
  const list = h('ul', { class: 'people' })
  const events = h('ol', { class: 'events' })
  const error = h('p', { class: 'error', role: 'alert' })
  const stopButton = h('button', { class: 'button quiet', type: 'button', onclick: stop }, T.live.stop)
  let lastStatus = new Map()

  async function stop() {
    const ok = await confirmDialog({ text: T.live.stopConfirm, yes: T.live.stopYes, no: T.live.stopNo, danger: true })
    if (!ok) return
    stopButton.disabled = true
    try {
      ctx.showTask(await api.cancel(ctx.task.id))
    } catch (err) {
      error.textContent = err.message
      stopButton.disabled = false
    }
  }

  function paint(task) {
    const c = task.counts
    const calling = c.calling ?? 0
    const noAnswer = [...NO_ANSWER].reduce((sum, s) => sum + (c[s] ?? 0), 0)
    const done = Object.entries(c)
      .filter(([status]) => status !== 'total' && !PENDING.has(status) && !NO_ANSWER.has(status))
      .reduce((sum, [, n]) => sum + n, 0)
    clear(
      counters,
      counter(T.live.calling(calling), 'active'),
      counter(T.live.done(done), 'good'),
      counter(T.live.noAnswer(noAnswer), 'warn'),
      c.queued ? counter(T.live.waiting(c.queued), 'idle') : null,
    )
    const changed = new Map(task.people.map((p) => [p.id, p.status]))
    clear(
      list,
      task.people.map((p) => {
        const row = personRow(p)
        if (lastStatus.size && lastStatus.get(p.id) !== p.status) row.classList.add('enter')
        return row
      }),
    )
    lastStatus = changed
  }

  function addEvents(fresh) {
    for (const event of fresh) events.prepend(h('li', { class: 'enter' }, event.text))
  }

  paint(ctx.task)
  addEvents(ctx.events)

  root.append(
    h(
      'section',
      { class: 'screen' },
      h('div', { class: 'title-row' }, h('h1', {}, T.live.title), h('span', { class: 'muted' }, ctx.task.goal_summary)),
      counters,
      list,
      h('h2', {}, T.live.events),
      events,
      error,
      h('div', { class: 'actions' }, stopButton),
    ),
  )

  return {
    update(task, fresh) {
      paint(task)
      addEvents(fresh)
    },
  }
}

function counter(text, tone) {
  return h('span', { class: `counter ${tone}` }, text)
}
