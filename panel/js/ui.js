// Ayudas para armar la interfaz sin frameworks: crear elementos, íconos de trazo y
// las piezas que se repiten (docs/32-diseno.md): el marcatextos con su estado, el
// tachado que se dibuja, la casilla de palomita, la onda y la confirmación en
// línea. Ni alert, ni confirm, ni modales: la pregunta sale donde estaba el botón.

export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag)
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue
    if (key === 'class') el.className = value
    else if (key === 'html') el.innerHTML = value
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

/** Íconos de trazo (los de la maqueta), con currentColor. */
const ICONS = {
  plus: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M10 4v12M4 10h12"/></svg>',
  sun: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="10" cy="10" r="3.4"/><path d="M10 2.5v1.8M10 15.7v1.8M2.5 10h1.8M15.7 10h1.8M4.7 4.7l1.3 1.3M14 14l1.3 1.3M4.7 15.3L6 14M14 6l1.3-1.3"/></svg>',
  moon: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M16 12.2A6.5 6.5 0 017.8 4a6.5 6.5 0 108.2 8.2z"/></svg>',
  up: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V4M7.5 8.5L12 4l4.5 4.5"/><path d="M4.5 14.5v3a2 2 0 002 2h11a2 2 0 002-2v-3"/></svg>',
  x: '<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M3 3l6 6M9 3L3 9"/></svg>',
  close: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M5 5l10 10M15 5L5 15"/></svg>',
  chev: '<svg class="chev" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 8l4.5 4.5L14.5 8"/></svg>',
  cal: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="4.5" width="13" height="12" rx="2"/><path d="M3.5 8.5h13M7 2.8v3.4M13 2.8v3.4"/></svg>',
  dl: '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M10 3.5v9M6.2 9L10 12.8 13.8 9M4 15.5h12"/></svg>',
  tick: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 12.5l5 5.5L21 3.5"/></svg>',
  strike: '<svg viewBox="0 0 100 12" preserveAspectRatio="none" aria-hidden="true"><path d="M1 7.5C20 5.8 45 6.6 62 5.6S88 4.4 99 5.2"/></svg>',
}

/** Un ícono como nodo (para meterlo en un botón junto al texto). */
export function icon(name) {
  const tpl = document.createElement('template')
  tpl.innerHTML = ICONS[name]
  return tpl.content.firstChild
}

export const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches

// ---------- El marcatextos ----------

/**
 * Qué marca lleva una persona según su estado (tabla de docs/32-diseno.md):
 * 'y' amarillo (en llamada, ya contestó), 'g' verde (resuelto), 'strike' tachado
 * (canceló o no quiere), 'p' rosa (te toca a ti), 's' gris lápiz (sin respuesta),
 * 'off' quitada a propósito (sin marca, en --ink-3) o '' (todavía no pasa nada).
 */
export function markOf(person) {
  switch (person.status) {
    case 'calling':
      return person.call_started_at ? 'y' : ''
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
      // Con problema o sin llamar porque se detuvo la ronda: te toca a ti. Sin nada: quitada a propósito.
      return person.issues?.length || person.outcome_note ? 'p' : 'off'
    default:
      return ''
  }
}

/** Grupo de la lista trabajada: 'yours' (te tocan a ti), 'done' (listos) o 'none' (sin respuesta). */
export function groupOf(person) {
  const mark = markOf(person)
  if (mark === 'g' || mark === 'strike') return 'done'
  if (mark === 's') return 'none'
  if (mark === 'p') return 'yours'
  return null // en cola, en llamada o quitada a propósito
}

/**
 * Nombre con su marcatextos. Regresa el nodo; `setMark` lo lleva a otro estado
 * con el barrido de la maqueta (el color nuevo barre encima del amarillo).
 */
export function marked(text, mark = '', { tag = 'span', className = 'nm' } = {}) {
  const host = h(tag, { class: 'mk-host' }, h('span', { class: `${className} mk` }, text))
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
  if (mark === 'y') return label.classList.add('y')
  if (!mark || mark === 'off') return label.classList.remove('y')
  // Resuelto, rosa o lápiz: con barrido encima del amarillo si lo había.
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
  const input = h('input', { type: 'checkbox', ...attrs })
  const label = h('label', { class: 'tick' }, input, h('span', { class: 'box' }), icon('tick'))
  return { label, input }
}

/** La onda de actividad: 22 barras. No es audio; solo dice que la llamada está viva. */
export function wave() {
  return h(
    'span',
    { class: 'wave', 'aria-hidden': 'true' },
    Array.from({ length: 22 }, (_, i) => h('i', { style: `--i:${i}` })),
  )
}

/** Mueve las barras de las ondas vivas (las filas con data-st="talk"). Regresa cómo pararlo. */
export function animateWaves(root) {
  if (reducedMotion()) return () => {}
  const timer = setInterval(() => {
    const now = performance.now()
    root.querySelectorAll('[data-st="talk"] .wave').forEach((w, k) => {
      w.querySelectorAll('i').forEach((bar, i) => {
        const v = 0.12 + Math.abs(Math.sin(now / 180 + i * 0.7 + k)) * 0.55 * Math.random() + 0.1 * Math.random()
        bar.style.transform = `scaleY(${Math.min(1, v).toFixed(2)})`
      })
    })
    root.querySelectorAll(':not([data-st="talk"]) > .c-state .wave i[style*="scaleY"]').forEach((bar) => {
      bar.style.transform = ''
    })
  }, 110)
  return () => clearInterval(timer)
}

/**
 * Confirmación en línea: reemplaza `button` por la pregunta con «sí» y «no» en el
 * mismo lugar. Resuelve true si la persona acepta; al responder vuelve el botón.
 */
export function confirmInline(button, { text, yes, no }) {
  return new Promise((resolve) => {
    const done = (answer) => {
      box.replaceWith(button)
      button.focus()
      resolve(answer)
    }
    const yesButton = h('button', { class: 'btn primary sm', type: 'button', onclick: () => done(true) }, yes)
    const box = h(
      'span',
      { class: 'ask', role: 'group', onkeydown: (e) => e.key === 'Escape' && done(false) },
      text ? h('span', { class: 'ask-q' }, text) : null,
      yesButton,
      h('button', { class: 'btn ghost sm', type: 'button', onclick: () => done(false) }, no),
    )
    button.replaceWith(box)
    yesButton.focus()
  })
}

/** «Ana López» → «Ana L.» (horario tomado); «AL» (apartado). */
export const shortName = (name = '') => {
  const parts = name.trim().split(/\s+/)
  return parts.length > 1 ? `${parts[0]} ${parts.at(-1)[0]}.` : parts[0] || ''
}
export const initials = (name = '') =>
  name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? '')
    .join('')

/** Segundos → «2:05» (cronómetro). */
export const clock = (seconds) => {
  const s = Math.max(0, Math.round(seconds))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}
