// Pantalla «Resultado»: la frase de resumen, la lista final, «Guardar lista»
// (el CSV del servidor guardado con deska.files.save, porque el sandbox no
// permite descargas) y «Nuevo encargo».

import { api } from '../api.js'
import { T } from '../texts.js'
import { clear, h, personRow } from '../ui.js'

export function mount(root, ctx) {
  const summary = h('p', { class: 'lead summary' })
  const list = h('ul', { class: 'people' })
  const title = h('h1')
  const message = h('p', { class: 'muted', role: 'status' })

  async function saveList() {
    message.textContent = ''
    try {
      const blob = await api.resultCsv(ctx.task.id)
      const saved = await deska.files.save(blob, T.result.fileName)
      if (saved) message.textContent = T.result.saved
    } catch (err) {
      message.textContent = err.code === 'not_focused' ? T.result.saveFocus : err.message ?? T.errors.server
    }
  }

  function paint(task) {
    title.textContent = task.status === 'cancelled' ? T.result.stoppedTitle : T.result.title
    summary.textContent = task.summary_line
    clear(list, task.people.map(personRow))
  }

  paint(ctx.task)
  root.append(
    h(
      'section',
      { class: 'screen' },
      title,
      summary,
      list,
      h(
        'div',
        { class: 'actions' },
        message,
        h('button', { class: 'button', type: 'button', onclick: () => ctx.goNew() }, T.result.again),
        h('button', { class: 'button primary', type: 'button', onclick: saveList }, T.result.save),
      ),
    ),
  )

  return { update: paint }
}
