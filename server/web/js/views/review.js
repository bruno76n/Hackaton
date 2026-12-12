// Pantalla «Revisar» (incluye «Leyendo»): lo que entendió Ronda antes de llamar.
// Mientras el servidor lee, la foto con una franja que la recorre y la lista
// vacía; al terminar, las personas con sus problemas en rosa, los horarios que
// se van a ofrecer y lo que va a decir la llamada. Cada cambio se guarda en
// orden y se pinta lo que regresa el servidor (él decide problemas y cuántas se
// llaman). «Llamar» y «Volver» se confirman en línea. docs/32-diseno.md.

import { api } from '../api.js'
import { T } from '../texts.js'
import { clear, confirmInline, h, icon, marked, reducedMotion, tickBox } from '../ui.js'

// Problemas que se arreglan corrigiendo el teléfono (llevan su campo chico).
const PHONE_ISSUES = ['invalid_phone', 'duplicate_phone', 'not_allowed_in_safe_mode']

const digits = (text) => String(text || '').replace(/\D/g, '')

/** «hoy 10:00 am» + «Limpieza» → «10:00 am, limpieza». */
function metaOf(person) {
  const when = (person.original_label || '').replace(/^hoy\s+/i, '')
  const note = person.note ? person.note.charAt(0).toLowerCase() + person.note.slice(1) : ''
  return [when, note].filter(Boolean).join(', ')
}

/** «2026-12-17T16:00:00-06:00» + 30 → «2026-12-17T16:30» (hora del negocio, sin zona). */
function addMinutes(startsAt, minutes) {
  const local = new Date(`${startsAt.slice(0, 16)}:00Z`)
  return new Date(local.getTime() + minutes * 60000).toISOString().slice(0, 16)
}

export function mount(root, ctx) {
  const taskId = ctx.task.id
  let queue = Promise.resolve()
  let rows = []
  let editingGoal = false

  const error = h('p', { class: 'err', role: 'alert' })

  /** Guarda en orden (un cambio a la vez) y pinta lo que responde el servidor. */
  function save(send) {
    error.textContent = ''
    const step = queue.then(send).then(
      (task) => {
        ctx.showTask(task)
        return true
      },
      (err) => {
        error.textContent = err.message
        return false
      },
    )
    queue = step
    return step
  }

  // ---------- Título y lo que entendimos ----------

  const lead = h('p', { class: 'lead', 'aria-live': 'polite' })
  const goalText = h('span')
  const goalView = h('p', {}, h('span', { class: 'who' }, T.review.understood), goalText)
  const changeButton = h('button', { class: 'lnk', type: 'button', onclick: editGoal }, T.review.change)
  const understood = h('div', { class: 'understood' }, goalView, changeButton)
  const notes = h('ul', { class: 'rv-notes' })

  function editGoal() {
    editingGoal = true
    const field = h('textarea', {
      class: 'inp rv-text', rows: 2, maxlength: 1000, value: ctx.task.goal_summary, 'aria-label': T.review.goalLabel,
      onkeydown: (e) => e.key === 'Escape' && closeGoal(),
    })
    const submit = async () => {
      const text = field.value.trim()
      if (!text || text === ctx.task.goal_summary) return closeGoal()
      if (await save(() => api.patchTask(taskId, { goal_summary: text }))) closeGoal()
    }
    clear(
      understood,
      h(
        'div',
        { class: 'rv-goal-ed' },
        h('span', { class: 'who' }, T.review.understood),
        field,
        h(
          'div',
          { class: 'rv-row' },
          h('button', { class: 'btn primary sm', type: 'button', onclick: submit }, T.review.save),
          h('button', { class: 'btn ghost sm', type: 'button', onclick: closeGoal }, T.review.cancel),
        ),
      ),
    )
    field.focus()
  }

  function closeGoal() {
    editingGoal = false
    clear(understood, goalView, changeButton)
    paintGoal(ctx.task)
    changeButton.focus()
  }

  function paintGoal(task) {
    understood.hidden = !task.goal_summary
    if (!editingGoal) goalText.textContent = task.goal_summary
    clear(notes, task.read_notes.map((note) => h('li', {}, note)))
  }

  // ---------- La foto ----------

  const scan = h('div', { class: 'scan', 'aria-hidden': 'true' })
  let photo = null
  if (ctx.upload?.url) {
    const more = h('button', { class: 'lnk more', type: 'button', 'aria-expanded': 'false' }, T.review.photoMore)
    photo = h(
      'figure',
      { class: 'photo clip' },
      h('div', { class: 'photo-in' }, h('div', { class: 'photo-img' }, h('img', { src: ctx.upload.url, alt: ctx.upload.name }), scan)),
      h('figcaption', {}, h('span', {}, ctx.upload.name), more),
    )
    more.addEventListener('click', () => {
      const clipped = photo.classList.toggle('clip')
      more.textContent = clipped ? T.review.photoMore : T.review.photoLess
      more.setAttribute('aria-expanded', String(!clipped))
    })
  } else if (ctx.task.file_name) {
    photo = h('p', { class: 'rv-file' }, ctx.task.file_name)
  }

  // ---------- La lista ----------

  const plist = h('ol', { class: 'plist' })

  function buildRow(person) {
    // `raw` y `e164`: como venía el número al leer (al guardar, el servidor ya lo regresa limpio).
    const row = {
      person, include: person.included, draft: person.phone_display, wasPhoneBad: false,
      raw: person.phone_raw || '', e164: person.phone_e164,
    }
    const tick = tickBox({
      'aria-label': T.review.callPerson(person.name),
      onchange: () => {
        row.include = tick.input.checked
        paintRow(row)
        savePeople()
      },
    })
    row.tick = tick.input
    row.name = h('input', {
      class: 'nm rv-edit', value: person.name, maxlength: 200, 'aria-label': T.review.nameLabel,
      onchange: savePeople,
    })
    const phoneAttrs = (cls, placeholder) => ({
      class: cls, maxlength: 40, inputmode: 'tel', autocomplete: 'off', placeholder,
      'aria-label': T.review.phoneLabel(person.name),
      oninput: (e) => {
        row.draft = e.target.value
        for (const other of [row.phone, row.fix]) if (other !== e.target) other.value = row.draft
      },
      onchange: savePeople,
    })
    row.phone = h('input', { ...phoneAttrs('ph rv-edit'), value: person.phone_display })
    row.fix = h('input', { ...phoneAttrs('inp', T.review.phonePlaceholder), value: person.phone_display })
    row.mark = h('span')
    row.flag = h('div', { class: 'flag' }, row.mark, row.fix)
    row.meta = h('div', { class: 'meta' })
    row.note = h('div', { class: 'note' })
    row.li = h(
      'li',
      { class: 'prow' },
      tick.label,
      h('div', {}, row.name, row.meta),
      row.phone,
      row.flag,
      row.note,
    )
    paintRow(row)
    return row
  }

  function paintRow(row) {
    const { person } = row
    const blocked = person.issues.length > 0
    const phoneBad = person.issues.some((code) => PHONE_ISSUES.includes(code))
    const typing = document.activeElement === row.phone || document.activeElement === row.fix

    row.tick.checked = row.include && !blocked
    row.tick.disabled = blocked
    row.li.classList.toggle('off', !row.include || blocked)
    if (document.activeElement !== row.name) row.name.value = person.name
    if (!typing) {
      row.draft = person.phone_display
      row.phone.value = row.fix.value = row.draft
    }
    row.meta.textContent = metaOf(person)

    // Problemas en rosa; si se corrigió el teléfono en esta sesión, en verde.
    const texts = person.issues.map((code) =>
      code === 'invalid_phone' && !digits(person.phone_display) ? T.review.noPhone : T.review.issues[code] ?? code,
    )
    const fixed = row.wasPhoneBad && !phoneBad && !blocked
    if (phoneBad) row.wasPhoneBad = true
    const label = texts.join('. ') || (fixed ? T.review.phoneFixed : '')
    if (row.mark.dataset.text !== label + phoneBad) {
      const fresh = label ? marked(label, fixed ? 'g' : 'p', { className: 'fl' }) : h('span')
      fresh.dataset.text = label + phoneBad
      row.mark.replaceWith(fresh)
      row.mark = fresh
    }
    row.flag.hidden = !label
    row.fix.hidden = !phoneBad

    // Nota informativa: el número venía escrito de otra forma (044, lada…).
    const changed =
      person.phone_e164 && person.phone_e164 === row.e164 && !row.raw.trim().startsWith('+') &&
      digits(row.raw) !== digits(person.phone_display)
    row.note.textContent = changed ? T.review.phoneFrom(row.raw) : ''
    row.note.hidden = !changed
  }

  function paintRows(task, entering) {
    const same = task.people.length === rows.length && task.people.every((p, i) => p.id === rows[i].person.id)
    if (same) {
      task.people.forEach((p, i) => {
        rows[i].person = p
        rows[i].include = p.included
        paintRow(rows[i])
      })
      return
    }
    rows = task.people.map(buildRow)
    clear(plist, rows.map((row) => row.li))
    // Las filas entran con la transición de .prow, escalonadas al terminar de leer.
    if (!entering || reducedMotion()) return rows.forEach((row) => row.li.classList.add('in'))
    requestAnimationFrame(() => rows.forEach((row, i) => setTimeout(() => row.li.classList.add('in'), i * 70)))
  }

  function peopleBody() {
    return rows.map((row) => ({
      id: row.person.id,
      name: row.name.value.trim(),
      // Sin cambios se manda el número ya normalizado (el texto bonito no basta para EUA).
      phone: row.draft === row.person.phone_display && row.person.phone_e164 ? row.person.phone_e164 : row.draft,
      original_at: row.person.original_at,
      note: row.person.note,
      include: row.include,
    }))
  }

  function savePeople() {
    const body = peopleBody()
    return save(() => api.putPeople(taskId, body))
  }

  // ---------- Horarios ----------

  const slotsBox = h('div')
  const slotsSection = h(
    'section',
    { class: 'slots-ed' },
    h('h2', { class: 'h2' }, T.review.slots),
    h('p', { class: 'fine' }, T.review.slotsHint),
    slotsBox,
  )
  let adding = null // el formulario abierto para agregar, si hay

  const slotsBody = (slots) => slots.map((slot) => ({ starts_at: slot.starts_at }))

  function addChip(suggested) {
    const chip = h('button', { class: 'chip add', type: 'button' }, T.review.addSlot)
    chip.addEventListener('click', () => openAdd(chip, suggested))
    return chip
  }

  function openAdd(chip, suggested) {
    const when = h('input', {
      class: 'inp rv-when', type: 'datetime-local', step: 300, value: suggested, 'aria-label': T.review.slotWhen,
    })
    const close = () => {
      adding = null
      form.replaceWith(chip)
      chip.focus()
    }
    const submit = async (e) => {
      e.preventDefault()
      if (!when.value) return when.focus()
      const added = { starts_at: `${when.value.slice(0, 16)}:00` }
      adding = null
      await save(() => api.putSlots(taskId, [...slotsBody(ctx.task.slots), added]))
    }
    const form = h(
      'form',
      { class: 'rv-add', onsubmit: submit, onkeydown: (e) => e.key === 'Escape' && close() },
      when,
      h('button', { class: 'btn primary sm', type: 'submit' }, T.review.slotAdd),
      h('button', { class: 'btn ghost sm', type: 'button', onclick: close }, T.review.cancel),
    )
    adding = form
    chip.replaceWith(form)
    when.focus()
  }

  function paintSlots(task) {
    slotsSection.hidden = !(task.kind === 'reschedule' || task.slots.length > 0)
    if (adding) return // no se repinta debajo de lo que la persona está escribiendo
    if (!task.slots.length) {
      return clear(slotsBox, h('p', { class: 'rv-empty' }, T.review.noSlots), h('div', { class: 'chips' }, addChip('')))
    }
    const days = new Map()
    for (const slot of task.slots) {
      if (!days.has(slot.day_label)) days.set(slot.day_label, [])
      days.get(slot.day_label).push(slot)
    }
    clear(
      slotsBox,
      [...days].map(([day, slots]) =>
        h(
          'div',
          { class: 'day' },
          h('span', { class: 'dn' }, day),
          h(
            'div',
            { class: 'chips' },
            slots.map((slot) =>
              h(
                'span',
                { class: 'chip' },
                slot.time_label,
                h(
                  'button',
                  {
                    type: 'button', 'aria-label': T.review.removeSlot(slot.label),
                    onclick: () => save(() => api.putSlots(taskId, slotsBody(ctx.task.slots.filter((s) => s.id !== slot.id)))),
                  },
                  icon('x'),
                ),
              ),
            ),
            addChip(addMinutes(slots.at(-1).starts_at, task.slot_minutes || 30)),
          ),
        ),
      ),
    )
  }

  // ---------- Lo que va a decir la llamada ----------

  const script = h('textarea', {
    class: 'inp rv-text', id: 'rv-script', rows: 8, maxlength: 4000, value: ctx.task.agent_instructions,
    'aria-label': T.review.script, hidden: true,
    onchange: () => save(() => api.patchTask(taskId, { agent_instructions: script.value.trim() })),
  })
  const scriptButton = h(
    'button',
    {
      class: 'lnk', type: 'button', 'aria-expanded': 'false', 'aria-controls': 'rv-script',
      onclick: () => {
        script.hidden = !script.hidden
        scriptButton.setAttribute('aria-expanded', String(!script.hidden))
        scriptButton.textContent = script.hidden ? T.review.script : T.review.scriptHide
        if (!script.hidden) script.focus()
      },
    },
    T.review.script,
  )
  const scriptSection = h('div', { class: 'rv-script' }, scriptButton, script)

  // ---------- Barra: volver o llamar ----------

  const backButton = h('button', { class: 'btn ghost', type: 'button', onclick: discard }, T.review.back)
  const callButton = h('button', { class: 'btn primary lg', type: 'button', onclick: call })
  const rules = ctx.me ? h('p', { class: 'fine' }, T.review.rules(ctx.me.calling_hours_label, ctx.me.max_attempts_per_person)) : h('p', { class: 'fine' })

  async function discard() {
    // Mientras lee todavía no se puede descartar: solo regresa (la ronda queda en «Tus rondas»).
    if (ctx.task.status === 'reading') return ctx.goNew()
    const ok = await confirmInline(backButton, { text: T.review.discardAsk, yes: T.review.discardYes, no: T.review.discardNo })
    if (!ok) return
    await queue
    try {
      await api.cancel(taskId)
      ctx.roundsChanged()
      ctx.goNew()
    } catch (err) {
      error.textContent = err.message
    }
  }

  async function call() {
    await queue // que el número de la pregunta ya cuente lo último guardado
    const n = ctx.task.callable_count
    if (!n) return
    const ok = await confirmInline(callButton, { text: T.review.confirm(n), yes: T.review.confirmYes, no: T.review.confirmNo })
    if (!ok) return
    await queue
    callButton.disabled = true
    try {
      ctx.showTask(await api.approve(taskId, ctx.task.callable_count))
    } catch (err) {
      error.textContent = err.message
      callButton.disabled = false
    }
  }

  // ---------- Pintar ----------

  let wasReading = null

  function paint(task) {
    const reading = task.status === 'reading'
    scan.hidden = !reading
    if (reading) {
      lead.textContent = T.review.reading
      callButton.textContent = T.review.callIdle
      callButton.disabled = true
    } else {
      const bad = task.people.filter((p) => p.issues.length > 0).length
      lead.textContent = T.review.read(task.people.length, bad)
      const n = task.callable_count ?? 0
      callButton.textContent = T.review.call(n)
      callButton.disabled = n === 0
      paintRows(task, wasReading === true)
    }
    paintGoal(task)
    paintSlots(task)
    scriptSection.hidden = reading
    if (reading) slotsSection.hidden = true
    if (document.activeElement !== script) script.value = task.agent_instructions
    wasReading = reading
  }

  root.append(
    h(
      'section',
      { class: 'scr rv' },
      h('h1', { class: 'h1' }, T.review.title),
      lead,
      understood,
      notes,
      h('div', { class: photo ? 'rv-grid' : 'rv-grid rv-solo' }, photo, plist),
      slotsSection,
      scriptSection,
      error,
      h('div', { class: 'bar' }, backButton, rules, callButton),
    ),
  )
  paint(ctx.task)

  return { update: paint }
}
