// Ayudas mínimas para armar la interfaz sin frameworks: crear elementos y las
// piezas de Ronda v2 que usa el tablero (docs/32-diseno.md): el marcatextos por
// estado, el tachado que se dibuja, la casilla de palomita, la onda y la
// confirmación en línea (en el sandbox de Deska no hay confirm(), y en Ronda
// tampoco hay modales). Copia reducida de panel/js/ui.js: los paneles no
// comparten archivos.

export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag)
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue
    if (key === 'class') el.className = value
    else if (key.startsWith('on')) el.addEventListener(key.slice(2), value)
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

const ICONS = {
  tick: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 12.5l5 5.5L21 3.5"/></svg>',
  strike: '<svg viewBox="0 0 100 12" preserveAspectRatio="none" aria-hidden="true"><path d="M1 7.5C20 5.8 45 6.6 62 5.6S88 4.4 99 5.2"/></svg>',
}

function icon(name) {
  const tpl = document.createElement('template')
  tpl.innerHTML = ICONS[name]
  return tpl.content.firstChild
}

const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches

// ---------- El marcatextos ----------

/**
 * Qué marca lleva una persona del tablero según su estado (tabla de
 * docs/32-diseno.md): 'y' amarillo (en llamada), 'g' verde (resuelto), 'strike'
 * tachado (canceló o no quiere), 'p' rosa (te toca a ti), 's' gris lápiz (sin
 * respuesta), 'off' quitada a propósito (sin marca, en --ink-3) o '' (en cola o
 * marcando). Como en el panel «Ronda», el amarillo es solo para quien ya contestó
 * (`person.answered`, que calcula views.js con los avisos del tablero).
 */
export function markOf(person, excluded = []) {
  if (person.issue) return 'p'
  if (excluded.includes(person.position)) return 'off'
  switch (person.status) {
    case 'calling':
      return person.answered ? 'y' : ''
    case 'confirmed':
    case 'rescheduled':
    case 'notified':
      return 'g'
    case 'cancelled':
    case 'do_not_call':
      return 'strike'
    case 'no_slot':
    case 'wrong_person':
    case 'other':
    case 'failed':
      return 'p'
    case 'voicemail':
    case 'no_answer':
      return 's'
    case 'excluded':
      return 'off'
    default:
      return ''
  }
}

/** Texto con su marcatextos. `setMark` lo lleva a otro estado con el barrido. */
export function marked(text, mark = '', { className = 'nm' } = {}) {
  const host = h('span', { class: 'mk-host' }, h('span', { class: `${className} mk` }, text))
  setMark(host, mark, { instant: true })
  return host
}

export function setMark(host, mark, { instant = false } = {}) {
  if (host.dataset.mark === mark) return
  host.dataset.mark = mark
  const label = host.querySelector('.mk')
  const quiet = instant || reducedMotion()
  host.classList.toggle('is-off', mark === 'off')
  if (mark === 'strike') {
    label.classList.remove('y', 'r', 'g', 'p', 's')
    if (!host.querySelector('svg')) host.append(icon('strike'))
    host.classList.add('strike')
    if (quiet) host.classList.add('on')
    else requestAnimationFrame(() => requestAnimationFrame(() => host.classList.add('on')))
    return
  }
  host.classList.remove('strike', 'on')
  host.querySelector('svg')?.remove()
  label.classList.remove('r', 'g', 'p', 's')
  if (mark === 'y') {
    if (quiet) label.classList.add('y')
    else requestAnimationFrame(() => requestAnimationFrame(() => label.classList.add('y')))
    return
  }
  if (!mark || mark === 'off') return label.classList.remove('y')
  // Resuelto, rosa o lápiz: el color nuevo barre encima del amarillo si lo había.
  label.classList.add(mark)
  if (quiet) {
    label.classList.add('r')
    label.classList.remove('y')
    return
  }
  requestAnimationFrame(() => requestAnimationFrame(() => label.classList.add('r')))
}

// ---------- Piezas ----------

/** Casilla con palomita de pluma. `attrs` van al <input type=checkbox>. */
export function tickBox(attrs = {}) {
  return h('label', { class: 'tick' }, h('input', { type: 'checkbox', ...attrs }), h('span', { class: 'box' }), icon('tick'))
}

/** La onda de actividad: 22 barras. No es audio; solo dice que la llamada está viva. */
export function wave() {
  return h(
    'span',
    { class: 'wave', 'aria-hidden': 'true' },
    Array.from({ length: 22 }, (_, i) => h('i', { style: `--i:${i}` })),
  )
}

/**
 * Confirmación en línea: reemplaza `button` por la pregunta con «sí» y «no» en el
 * mismo lugar. Resuelve true si la persona acepta; al responder vuelve el botón.
 */
export function confirmInline(button, { text, yes, no }) {
  return new Promise((resolve) => {
    const done = (answer) => {
      box.replaceWith(button)
      if (!answer) button.focus()
      resolve(answer)
    }
    const yesButton = h('button', { class: 'btn primary sm', type: 'button', onclick: () => done(true) }, yes)
    const box = h(
      'span',
      { class: 'ask', role: 'group', onkeydown: (e) => e.key === 'Escape' && done(false) },
      h('span', { class: 'ask-q' }, text),
      yesButton,
      h('button', { class: 'btn ghost sm', type: 'button', onclick: () => done(false) }, no),
    )
    button.replaceWith(box)
    yesButton.focus()
  })
}
