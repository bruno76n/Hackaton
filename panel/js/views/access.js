// Pantalla «Acceso»: la marca, el campo del código y, a la derecha, una lista de
// ejemplo ya trabajada que se marca sola al cargar (la única animación que ocurre
// sin que el usuario haga nada). El código lo valida y guarda app.js (ctx.enter).

import { T } from '../texts.js'
import { h, marked, reducedMotion, setMark } from '../ui.js'

const FIRST_MARK_MS = 500
const MARK_STEP_MS = 260

export function mount(root, ctx) {
  const input = h('input', {
    id: 'code', class: 'inp', type: 'password', autocomplete: 'off', required: true, maxlength: 200,
    placeholder: T.access.placeholder, 'aria-describedby': 'code-err',
  })
  const error = h('p', { id: 'code-err', class: 'err', role: 'alert' })
  const button = h('button', { class: 'btn primary lg', type: 'submit' }, T.access.button)

  async function submit(event) {
    event.preventDefault()
    const code = input.value.trim()
    if (!code) return
    error.textContent = ''
    button.disabled = true
    try {
      await ctx.enter(code)
    } catch (err) {
      error.textContent = err.status === 401 ? T.access.wrong : err.message
      button.disabled = false
      input.focus()
    }
  }

  // Las filas nacen sin marca y se marcan una tras otra; sin movimiento, ya marcadas.
  const still = reducedMotion()
  const rows = T.access.sample.map(([name, mark, result, strong]) => {
    const host = marked(name, still ? mark : '')
    return { host, mark, li: h('li', {}, host, h('span', { class: 'res' }, strong ? h('b', {}, result) : result)) }
  })
  const timers = still
    ? []
    : rows.map(({ host, mark }, i) => setTimeout(() => setMark(host, mark), FIRST_MARK_MS + i * MARK_STEP_MS))

  root.append(
    h(
      'section',
      { class: 'access' },
      h(
        'div',
        {},
        h('span', { class: 'brand', role: 'img', 'aria-label': T.product }, 'ronda'),
        h('p', { class: 'tag' }, T.access.tag),
        h(
          'form',
          { class: 'code', onsubmit: submit },
          h('label', { for: 'code' }, T.access.field),
          h('div', { class: 'row' }, input, button),
          error,
          h('p', { class: 'fine' }, T.access.help),
        ),
      ),
      h(
        'figure',
        { class: 'sample' },
        h('ol', {}, rows.map((row) => row.li)),
        h('figcaption', {}, T.access.sampleCaption),
      ),
    ),
  )
  input.focus()

  return {
    destroy() {
      timers.forEach(clearTimeout)
    },
  }
}
