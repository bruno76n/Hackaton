// Ayudas mínimas para armar la interfaz sin frameworks: crear elementos,
// el diálogo de confirmación propio (en el sandbox no hay confirm()) y las
// piezas que se repiten entre pantallas (pastillas y filas de personas).

export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag)
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue
    if (key === 'class') el.className = value
    else if (key.startsWith('on')) el.addEventListener(key.slice(2), value)
    else if (key === 'value') el.value = value
    else if (key in el && typeof value !== 'string') el[key] = value
    else el.setAttribute(key, value === true ? '' : value)
  }
  append(el, children)
  return el
}

function append(el, children) {
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue
    el.append(child instanceof Node ? child : document.createTextNode(String(child)))
  }
}

export function clear(el, ...children) {
  el.replaceChildren()
  append(el, children)
  return el
}

/** Diálogo propio dentro de la página. Resuelve true si la persona acepta. */
export function confirmDialog({ text, yes, no, danger = false }) {
  return new Promise((resolve) => {
    const close = (answer) => {
      dialog.close()
      dialog.remove()
      resolve(answer)
    }
    const dialog = h(
      'dialog',
      { class: 'dialog', oncancel: (e) => (e.preventDefault(), close(false)) },
      h('p', { class: 'dialog-text' }, text),
      h(
        'div',
        { class: 'actions' },
        h('button', { class: 'button', type: 'button', onclick: () => close(false) }, no),
        h(
          'button',
          { class: danger ? 'button danger' : 'button primary', type: 'button', onclick: () => close(true) },
          yes,
        ),
      ),
    )
    document.body.append(dialog)
    dialog.showModal()
  })
}

/** Familia de color de cada estado de persona (docs/31-diseno-y-textos.md). */
const TONES = {
  confirmed: 'good', rescheduled: 'good', notified: 'good',
  calling: 'active',
  voicemail: 'warn', no_answer: 'warn', no_slot: 'warn', wrong_person: 'warn', other: 'warn',
  cancelled: 'bad', failed: 'bad', do_not_call: 'bad',
  queued: 'idle', excluded: 'idle',
}

export function pill(status, label) {
  const tone = TONES[status] ?? 'idle'
  return h(
    'span',
    { class: `pill ${tone}` },
    status === 'calling' ? h('span', { class: 'wave', 'aria-hidden': 'true' }, h('i'), h('i'), h('i')) : null,
    label,
  )
}

/** Lo que se acordó con la persona, para la columna de al lado de la pastilla. */
export function outcomeText(person) {
  return person.new_slot_label || person.outcome_note || ''
}

/** Fila de persona para «En vivo» y «Resultado». */
export function personRow(person) {
  return h(
    'li',
    { class: `person ${person.status}`, 'data-id': person.id },
    h(
      'div',
      { class: 'person-main' },
      h('span', { class: 'person-name' }, person.name || '—'),
      h('span', { class: 'person-phone' }, person.phone_display),
    ),
    pill(person.status, person.status_label),
    h('span', { class: 'person-outcome' }, outcomeText(person)),
  )
}
