// Pantalla «Nueva»: qué necesitas (con ideas que llenan el campo), tu lista
// (soltar, pegar, elegir o la agenda de ejemplo), de parte de quién llamamos y
// «Leer lista». Todavía no se llama a nadie: el servidor lee la lista y la
// siguiente pantalla la enseña para revisarla. Si la lectura anterior falló, el
// error del servidor sale arriba.

import { api } from '../api.js'
import { store } from '../store.js'
import { T } from '../texts.js'
import { clear, h, icon } from '../ui.js'

const ACCEPT = '.jpg,.jpeg,.png,.heic,.heif,.webp,.xlsx,.csv,.txt'
const SAMPLE_URL = 'assets/agenda-ejemplo.jpg'
// Imágenes que el navegador sabe pintar como miniatura (HEIC no).
const PREVIEWABLE = /^image\/(png|jpeg|webp|gif)$/

/** Qué tipo de archivo es, para el texto chico debajo del nombre. */
function kindOf(file) {
  const ext = file.name.split('.').pop().toLowerCase()
  if (file.type.startsWith('image/') || ['jpg', 'jpeg', 'png', 'heic', 'heif', 'webp'].includes(ext)) return 'image'
  if (ext === 'xlsx') return 'sheet'
  if (ext === 'csv') return 'csv'
  return 'other'
}

export function mount(root, ctx, { error: readError = '', draft = '' } = {}) {
  let file = null
  let previewUrl = null // de esta pantalla hasta que se entrega a app.js

  // 1. El pedido
  const request = h('textarea', {
    id: 'req', class: 'req', rows: 3, maxlength: 4000, placeholder: T.new.placeholder, oninput: refresh,
    value: draft,
  })
  const ideas = h(
    'div',
    { class: 'ideas' },
    h('span', {}, T.new.ideas),
    T.new.examples.map((text) =>
      h(
        'button',
        { class: 'lnk', type: 'button', onclick: () => ((request.value = text), refresh(), request.focus()) },
        text,
      ),
    ),
  )

  // 2. La lista
  const picker = h('input', {
    type: 'file', accept: ACCEPT, hidden: true,
    onchange: () => {
      if (picker.files[0]) choose(picker.files[0])
      picker.value = ''
    },
  })
  const drop = h('div', {
    class: 'drop', 'aria-labelledby': 'list-h',
    ondragover: (e) => (e.preventDefault(), drop.classList.add('over')),
    ondragleave: () => drop.classList.remove('over'),
    ondrop: (e) => {
      e.preventDefault()
      drop.classList.remove('over')
      if (e.dataTransfer.files[0]) choose(e.dataTransfer.files[0])
    },
  })

  function choose(chosen) {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    file = chosen
    previewUrl = file && PREVIEWABLE.test(file.type) ? URL.createObjectURL(file) : null
    error.textContent = ''
    renderDrop()
    refresh()
  }

  async function useSample(event) {
    const link = event.currentTarget
    link.disabled = true
    error.textContent = ''
    try {
      const response = await fetch(SAMPLE_URL)
      if (!response.ok) throw new Error(`${SAMPLE_URL}: ${response.status}`)
      const blob = await response.blob()
      choose(new File([blob], T.new.sampleFile, { type: 'image/jpeg' }))
    } catch {
      error.textContent = T.new.sampleFailed
      link.disabled = false
    }
  }

  function renderDrop() {
    drop.classList.toggle('filled', Boolean(file))
    if (!file) {
      clear(
        drop,
        h('div', { class: 'ic' }, icon('up')),
        h(
          'div',
          { class: 'txt' },
          h('b', {}, T.new.dropTitle),
          h('span', {}, T.new.dropHint),
          h('button', { class: 'lnk', type: 'button', onclick: useSample }, T.new.sampleLink),
        ),
        h('button', { class: 'btn ghost', type: 'button', onclick: () => picker.click() }, T.new.pick),
        picker,
      )
      return
    }
    const kind = kindOf(file)
    clear(
      drop,
      previewUrl
        ? h('img', { class: 'thumb', src: previewUrl, alt: '' })
        : h('div', { class: 'ic file-ext', 'aria-hidden': 'true' }, file.name.split('.').pop().toLowerCase()),
      h('div', { class: 'txt' }, h('b', {}, file.name), h('span', {}, T.new.fileKind[kind])),
      h(
        'button',
        { class: 'btn ghost sm', type: 'button', onclick: () => (choose(null), drop.querySelector('.btn')?.focus()) },
        T.new.remove,
      ),
    )
  }
  renderDrop()

  // Pegar un archivo (una foto copiada, un CSV) con la pantalla abierta. El texto pegado sigue normal.
  function onPaste(event) {
    const pasted = event.clipboardData?.files?.[0]
    if (!pasted) return
    event.preventDefault()
    choose(pasted)
  }
  document.addEventListener('paste', onPaste)

  // 3. De parte de quién
  const from = h('input', {
    id: 'from', class: 'inp from', maxlength: 200, autocomplete: 'organization',
    placeholder: T.new.fromPlaceholder, oninput: refresh,
  })
  store.getBusinessName().then((name) => {
    if (name && !from.value) {
      from.value = name
      refresh()
    }
  })

  // 4. Leer lista
  const error = h('p', { class: 'err', role: 'alert' })
  const readButton = h('button', { class: 'btn primary lg', type: 'button', onclick: read }, T.new.read)
  const hint = h('p', { class: 'fine', 'aria-live': 'polite' })

  function refresh() {
    const missing = [!request.value.trim() && T.new.missing.request, !file && T.new.missing.list, !from.value.trim() && T.new.missing.from].filter(Boolean)
    readButton.disabled = missing.length > 0
    hint.textContent = missing.length ? T.new.missing.say(missing) : T.new.readHint
  }

  async function read() {
    const businessName = from.value.trim()
    const requestText = request.value.trim()
    error.textContent = ''
    readButton.disabled = true
    readButton.textContent = T.new.reading
    try {
      const created = await api.createTask({ businessName, requestText, file })
      store.setBusinessName(businessName)
      const upload = { url: previewUrl, name: file.name }
      previewUrl = null // ahora es de app.js
      ctx.openTask(created.id, { upload })
    } catch (err) {
      error.textContent = err.message
      readButton.textContent = T.new.read
      refresh()
    }
  }

  root.append(
    h(
      'section',
      { class: 'scr new' },
      readError ? h('p', { class: 'err read-failed', role: 'alert' }, h('b', {}, T.new.readFailed), ' ', readError) : null,
      h('label', { class: 'q', for: 'req' }, T.new.question),
      request,
      ideas,
      h('span', { class: 'field-h', id: 'list-h' }, T.new.list),
      drop,
      h('label', { class: 'field-h', for: 'from' }, T.new.from),
      from,
      h('div', { class: 'actions' }, readButton, hint),
      error,
    ),
  )
  refresh()

  return {
    destroy() {
      document.removeEventListener('paste', onPaste)
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    },
  }
}
