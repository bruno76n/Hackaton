// Pantalla «Acceso»: pide el código del demo una sola vez, lo valida con
// GET /v1/me y lo guarda en deska.storage (lo hace app.js con onEnter).

import { T } from '../texts.js'
import { h } from '../ui.js'

export function mount(root, ctx) {
  const input = h('input', {
    class: 'input', id: 'code', type: 'password', autocomplete: 'off', required: true, maxlength: 200,
  })
  const error = h('p', { class: 'error', role: 'alert' })
  const button = h('button', { class: 'button primary', type: 'submit' }, T.access.button)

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
    }
  }

  root.append(
    h(
      'form',
      { class: 'screen narrow', onsubmit: submit },
      h('h1', {}, T.access.title),
      h('p', { class: 'lead' }, T.access.text),
      h('label', { class: 'label', for: 'code' }, T.access.field),
      input,
      error,
      h('div', { class: 'actions' }, button),
    ),
  )
}
