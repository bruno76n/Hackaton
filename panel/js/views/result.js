// Pantalla «Lista trabajada» (docs/32-diseno.md): «Nueva ronda», «Guardar lista»
// (el CSV del servidor con deska.files.save; en la web el SDK lo descarga) y, si
// alguien quedó con horario nuevo, «Agregar a mi calendario» (el .ics), lo
// que pediste, la frase de resumen y los tres grupos: «Te tocan a ti», «Listos»
// (se despliega la llamada de cada persona) y «Sin respuesta». Puede seguir
// llegando update(task) mientras terminan las llamadas tras detener.

import { api } from '../api.js'
import { T } from '../texts.js'
import { clear, groupOf, h, icon, markOf, marked, setMark } from '../ui.js'

export function mount(root, ctx) {
  const quote = h('p', { class: 'quote' })
  const lead = h('p', { class: 'lead' })
  const groups = h('div')
  const error = h('p', { class: 'err', role: 'alert' })
  const saveLabel = h('span', {}, T.result.save)
  const saveButton = h('button', { class: 'btn primary', type: 'button', onclick: saveList }, icon('dl'), saveLabel)
  const calendarButton = h('button', { class: 'btn ghost', type: 'button', onclick: saveCalendar }, icon('cal'), T.result.calendar)
  const actions = h('div', { class: 'res-actions' }, h('button', { class: 'btn ghost', type: 'button', onclick: () => ctx.goNew() }, T.result.newRound), saveButton)
  const painted = new Map() // id de persona → marca ya pintada (para barrer solo lo que cambió)
  const open = new Set() // personas de «Listos» desplegadas

  /** Baja un archivo del servidor y lo guarda con el SDK; regresa si quedó guardado. */
  async function saveFile(button, download, fileName) {
    error.textContent = ''
    button.disabled = true
    try {
      return await deska.files.save(await download(ctx.task.id), fileName)
    } catch (err) {
      error.textContent = err.code === 'not_focused' ? T.result.saveFocus : err.message ?? T.errors.server
      return false
    } finally {
      button.disabled = false
    }
  }

  async function saveList() {
    if (await saveFile(saveButton, api.resultCsv, T.result.fileName)) saveLabel.textContent = T.result.saved
  }

  let calendarTimer = 0
  async function saveCalendar() {
    if (!(await saveFile(calendarButton, api.resultIcs, T.result.calendarFileName))) return
    calendarButton.textContent = T.result.calendarSaved
    clearTimeout(calendarTimer)
    calendarTimer = setTimeout(() => clear(calendarButton, icon('cal'), T.result.calendar), 3000)
  }

  /** Nombre con su marca: al montar ya puesta; si cambió desde el último pintado, con barrido. */
  function name(person) {
    const mark = markOf(person)
    const before = painted.get(person.id)
    painted.set(person.id, mark)
    if (before === undefined || before === mark) return marked(person.name, mark)
    const host = marked(person.name, before)
    requestAnimationFrame(() => setMark(host, mark))
    return host
  }

  function yourRow(person) {
    return h('div', { class: 'yrow' }, h('span', { class: 'nm' }, name(person)), h('span', { class: 'why' }, whyYours(person)))
  }

  /** Las que se quitaron a propósito en Revisar: siguen en la lista, aunque no se llamaron. */
  function removedLine(people) {
    if (!people.length) return null
    return h('p', { class: 'fine res-removed' }, T.result.removed(people.map((p) => p.name)))
  }

  function noneRow(person) {
    return h('div', { class: 'yrow' }, h('span', { class: 'nm' }, name(person)), h('span', { class: 'why' }, person.outcome_note || person.status_label))
  }

  function doneRow(person) {
    const row = h('div', { class: 'rrow' })
    const details = h(
      'div',
      { class: 'tr', id: `tr-${person.id}` },
      person.summary ? h('p', {}, person.summary) : null,
      ctx.events.filter((e) => e.person_id === person.id).map((e) => h('p', {}, e.text)),
      h(
        'p',
        { class: 'fine' },
        [person.duration_s ? T.result.lasted(T.live.duration(person.duration_s)) : '', T.result.callTo(person.phone_display)]
          .filter(Boolean)
          .join(' '),
      ),
    )
    const button = h(
      'button',
      { class: 'rr', type: 'button', 'aria-expanded': 'false', 'aria-controls': details.id, onclick: () => toggle(!row.classList.contains('open')) },
      h('span', { class: 'nm' }, name(person)),
      h('span', { class: 'old' }, person.original_label),
      h('span', { class: 'new' }, person.new_slot_label || person.status_label, person.outcome_note ? h('small', {}, person.outcome_note) : null),
      icon('chev'),
    )
    function toggle(on) {
      row.classList.toggle('open', on)
      button.setAttribute('aria-expanded', String(on))
      if (on) open.add(person.id)
      else open.delete(person.id)
    }
    row.append(button, details)
    toggle(open.has(person.id))
    return row
  }

  function group(title, people, rows, { hint = null, head = null, hideEmpty = false } = {}) {
    if (!people.length && hideEmpty) return null
    return h(
      'section',
      { class: 'grp' },
      h('div', { class: 'grp-h' }, h('h2', { class: 'h2' }, title), h('span', { class: 'n' }, people.length), people.length && hint ? h('span', { class: 'fine' }, hint) : null),
      people.length ? [head, ...people.map(rows)] : h('p', { class: 'empty-grp' }, T.result.empty),
    )
  }

  let lastPaint = ''
  function paint(task) {
    // El sondeo repite el mismo encargo cada 2 s: solo se vuelve a pintar si algo cambió.
    const key = JSON.stringify([task.people, task.summary_line, ctx.events.length])
    if (key === lastPaint) return
    lastPaint = key
    // «Agregar a mi calendario» solo si alguien quedó con horario nuevo (si no, no hay .ics).
    if (task.people.some((p) => p.new_slot_label)) actions.append(calendarButton)
    else calendarButton.remove()
    quote.textContent = T.result.asked(task.request_text)
    lead.textContent = task.summary_line
    const of = (g) => task.people.filter((p) => groupOf(p) === g)
    const cols = T.result.cols
    clear(
      groups,
      group(T.result.yours, of('yours'), yourRow),
      group(T.result.done, of('done'), doneRow, {
        hint: T.result.doneHint,
        head: h('div', { class: 'colh' }, h('span', {}, cols.person), h('span', { class: 'o' }, cols.original), h('span', {}, cols.outcome), h('span')),
      }),
      group(T.result.none, of('none'), noneRow, { hideEmpty: true }),
      removedLine(task.people.filter((p) => markOf(p) === 'off')),
    )
  }

  for (const person of ctx.task.people) painted.set(person.id, markOf(person))
  paint(ctx.task)
  root.append(
    h(
      'section',
      { class: 'scr result' },
      h('div', { class: 'res-top' }, h('h1', { class: 'h1' }, T.result.title), actions),
      error,
      quote,
      lead,
      groups,
    ),
  )

  return { update: paint }
}

/** El motivo de «Te tocan a ti»: la nota del servidor, los problemas de la lista o su estado. */
function whyYours(person) {
  if (person.outcome_note) return person.outcome_note
  if (person.issues?.length) {
    const issues = person.issues.map((i) => (i === 'invalid_phone' && !person.phone_raw ? T.review.noPhone : T.review.issues[i] ?? i))
    return `${issues.join('. ')}. ${T.result.notCalled}`
  }
  return person.status_label
}
