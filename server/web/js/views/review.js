// Pantalla «Revisar»: lo que entendió Ronda antes de llamar. El encargo en una
// frase, las dudas de la lectura, la lista editable, los horarios libres y lo
// que va a decir la llamada. Cada cambio se guarda al salir del campo; el
// servidor responde con la lista revisada (problemas y cuántos se llaman) y
// aquí solo se pinta. «Llamar» pide confirmación con el número exacto.

import { api } from '../api.js'
import { T } from '../texts.js'
import { clear, confirmDialog, h } from '../ui.js'

export function mount(root, ctx) {
  const taskId = ctx.task.id
  let queue = Promise.resolve()
  let rows = []

  const saveState = h('span', { class: 'save-state', 'aria-live': 'polite' })
  const error = h('p', { class: 'error', role: 'alert' })

  /** Guarda en orden (un cambio a la vez) y pinta lo que responde el servidor. */
  function save(send) {
    saveState.textContent = T.review.saving
    error.textContent = ''
    queue = queue
      .then(send)
      .then(
        (task) => {
          saveState.textContent = T.review.saved
          ctx.showTask(task)
        },
        (err) => {
          saveState.textContent = ''
          error.textContent = err.message
        },
      )
    return queue
  }

  // ---------- El encargo y las dudas ----------

  const goal = h('input', {
    class: 'input goal', id: 'goal', maxlength: 1000, value: ctx.task.goal_summary,
    onchange: () => save(() => api.patchTask(taskId, { goal_summary: goal.value.trim() })),
  })
  const notes = h('div')

  // ---------- La lista ----------

  const tbody = h('tbody')

  function buildRows(people) {
    rows = people.map((person) => {
      const check = h('input', {
        type: 'checkbox', checked: person.included, 'aria-label': `${T.review.columns.include}: ${person.name}`,
        onchange: savePeople,
      })
      const name = h('input', {
        class: 'cell-input', value: person.name, maxlength: 200, 'aria-label': T.review.columns.name,
        onchange: savePeople,
      })
      const phone = h('input', {
        class: 'cell-input phone', value: person.phone_display, maxlength: 40, inputmode: 'tel',
        'aria-label': T.review.columns.phone, onchange: savePeople,
      })
      const issue = h('span', { class: 'issue' })
      const tr = h(
        'tr',
        {},
        h('td', { class: 'col-check' }, check),
        h('td', {}, name, issue),
        h('td', {}, phone),
        h('td', { class: 'muted' }, person.original_label),
      )
      return { person, tr, check, name, phone, issue }
    })
    clear(tbody, rows.map((row) => row.tr))
    paintRows()
  }

  function paintRows() {
    for (const row of rows) {
      const { person } = row
      const issues = person.issues.map((code) => T.review.issues[code] ?? code)
      row.issue.textContent = issues.join(' · ')
      row.tr.classList.toggle('has-issue', issues.length > 0)
      row.tr.classList.toggle('left-out', !person.included || issues.length > 0)
      // El teléfono se reescribe ya normalizado, salvo que la persona lo esté editando.
      if (document.activeElement !== row.phone) row.phone.value = person.phone_display
    }
  }

  function peopleBody() {
    return rows.map(({ person, check, name, phone }) => ({
      id: person.id,
      name: name.value.trim(),
      // Sin cambios se manda el número ya normalizado (el texto bonito no basta para EUA).
      phone: phone.value === person.phone_display && person.phone_e164 ? person.phone_e164 : phone.value,
      original_at: person.original_at,
      note: person.note,
      include: check.checked,
    }))
  }

  function savePeople() {
    const body = peopleBody()
    return save(() => api.putPeople(taskId, body))
  }

  // ---------- Horarios ----------

  const slotList = h('ul', { class: 'slots' })
  const slotInput = h('input', {
    class: 'input slot-input', type: 'datetime-local', step: 300, 'aria-label': T.review.addSlot,
  })
  const slotSection = h(
    'section',
    { class: 'block' },
    h('h2', {}, T.review.slots),
    slotList,
    h(
      'div',
      { class: 'add-slot' },
      slotInput,
      h('button', { class: 'button', type: 'button', onclick: addSlot }, T.review.addSlot),
    ),
  )

  function slotsBody(slots) {
    return slots.map((slot) => ({ starts_at: slot.starts_at }))
  }

  function paintSlots(task) {
    slotSection.hidden = !(task.kind === 'reschedule' || task.slots.length > 0)
    if (!task.slots.length) return clear(slotList, h('li', { class: 'muted' }, T.review.noSlots))
    clear(
      slotList,
      task.slots.map((slot) =>
        h(
          'li',
          { class: 'slot' },
          h('span', {}, slot.label),
          h(
            'button',
            {
              class: 'link', type: 'button', 'aria-label': `${T.review.removeSlot} ${slot.label}`,
              onclick: () => {
                const rest = ctx.task.slots.filter((s) => s.id !== slot.id)
                save(() => api.putSlots(taskId, slotsBody(rest)))
              },
            },
            T.review.removeSlot,
          ),
        ),
      ),
    )
  }

  function addSlot() {
    if (!slotInput.value) return slotInput.focus()
    // Sin zona: el servidor la toma en la zona del negocio.
    const startsAt = slotInput.value.length === 16 ? `${slotInput.value}:00` : slotInput.value
    const body = [...slotsBody(ctx.task.slots), { starts_at: startsAt }]
    save(() => api.putSlots(taskId, body)).then(() => (slotInput.value = ''))
  }

  // ---------- Lo que va a decir la llamada ----------

  const instructions = h('textarea', {
    class: 'input', rows: 8, maxlength: 4000, value: ctx.task.agent_instructions,
    'aria-label': T.review.instructions,
    onchange: () => save(() => api.patchTask(taskId, { agent_instructions: instructions.value.trim() })),
  })

  // ---------- Llamar o descartar ----------

  const callButton = h('button', { class: 'button primary', type: 'button', onclick: call })

  async function call() {
    await queue // primero lo que falte por guardar
    const n = ctx.task.callable_count
    if (!n) return
    const ok = await confirmDialog({ text: T.review.confirm(n), yes: T.review.confirmYes, no: T.review.confirmNo })
    if (!ok) return
    callButton.disabled = true
    try {
      ctx.showTask(await api.approve(taskId, n))
    } catch (err) {
      error.textContent = err.message
      callButton.disabled = false
    }
  }

  async function discard() {
    await queue
    const ok = await confirmDialog({
      text: T.review.discardConfirm, yes: T.review.discardYes, no: T.review.discardNo, danger: true,
    })
    if (!ok) return
    try {
      await api.cancel(taskId)
      ctx.goNew()
    } catch (err) {
      error.textContent = err.message
    }
  }

  function paint(task) {
    clear(
      notes,
      task.read_notes.length
        ? h('div', { class: 'notice warn' }, h('strong', {}, T.review.notes), h('ul', {}, task.read_notes.map((n) => h('li', {}, n))))
        : null,
    )
    paintSlots(task)
    const n = task.callable_count ?? 0
    callButton.textContent = T.review.call(n)
    callButton.disabled = n === 0
  }

  buildRows(ctx.task.people)
  paint(ctx.task)

  root.append(
    h(
      'section',
      { class: 'screen' },
      h('h1', {}, T.review.title),
      h('label', { class: 'label', for: 'goal' }, T.review.goal),
      goal,
      notes,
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
        tbody,
      ),
      slotSection,
      h('details', { class: 'block' }, h('summary', {}, T.review.instructions), instructions),
      error,
      h(
        'div',
        { class: 'actions spread' },
        h('button', { class: 'button quiet', type: 'button', onclick: discard }, T.review.discard),
        h('div', { class: 'actions' }, saveState, callButton),
      ),
    ),
  )

  return {
    update(task) {
      const sameRows =
        task.people.length === rows.length && task.people.every((p, i) => p.id === rows[i].person.id)
      if (sameRows) {
        task.people.forEach((p, i) => (rows[i].person = p))
        paintRows()
      } else {
        buildRows(task.people)
      }
      paint(task)
    },
  }
}
