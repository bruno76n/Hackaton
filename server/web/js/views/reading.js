// Pantalla «Leyendo»: espera a que el servidor lea la lista. Muestra la foto
// que se acaba de subir (si la hay en esta sesión). El sondeo lo hace app.js.

import { T } from '../texts.js'
import { h } from '../ui.js'

export function mount(root, ctx) {
  const preview = ctx.takePreview()
  root.append(
    h(
      'section',
      { class: 'screen reading' },
      h('span', { class: 'wave big', 'aria-hidden': 'true' }, h('i'), h('i'), h('i')),
      h('h1', {}, T.reading.title),
      h('p', { class: 'lead' }, T.reading.text),
      preview ? h('img', { class: 'preview', src: preview, alt: '' }) : null,
    ),
  )
  return {
    destroy() {
      if (preview) URL.revokeObjectURL(preview)
    },
  }
}
