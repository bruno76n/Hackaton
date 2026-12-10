// Pantalla «Nuevo encargo»: quién llama, la lista (soltar, pegar o elegir un
// archivo), qué se necesita y «Preparar». Abajo, los encargos recientes para
// retomar uno. Si el último encargo no se pudo leer, el error sale arriba.

import { api } from '../api.js'
import { store } from '../store.js'
import { T } from '../texts.js'
import { clear, h } from '../ui.js'

const ACCEPT = '.jpg,.jpeg,.png,.heic,.heif,.webp,.xlsx,.csv,.txt'

export function mount(root, ctx, { error: initialError = '' } = {}) {
  let file = null
  let previewUrl = null

  const who = h('input', {
    class: 'input', id: 'who', maxlength: 200, autocomplete: 'off', placeholder: T.new.whoPlaceholder,
  })
  store.getBusinessName().then((name) => {
    if (name && !who.value) who.value = name
  })

  const picker = h('input', {
    type: 'file', accept: ACCEPT, hidden: true, onchange: () => choose(picker.files[0]),
  })
  const dropBody = h('div', { class: 'drop-body' })
  const drop = h(
    'div',
    {
      class: 'drop',
      ondragover: (e) => (e.preventDefault(), drop.classList.add('over')),
      ondragleave: () => drop.classList.remove('over'),
      ondrop: (e) => {
        e.preventDefault()
        drop.classList.remove('over')
        choose(e.dataTransfer.files[0])
      },
    },
    dropBody,
    picker,
  )

  function choose(chosen) {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    file = chosen ?? null
    previewUrl = file && /^image\/(png|jpeg|webp|gif)$/.test(file.type) ? URL.createObjectURL(file) : null
    renderDrop()
  }

  function renderDrop() {
    drop.classList.toggle('has-file', Boolean(file))
    if (!file) {
      clear(
        dropBody,
        h('p', {}, T.new.drop),
        h('button', { class: 'link', type: 'button', onclick: () => picker.click() }, T.new.pick),
      )
      return
    }
    clear(
      dropBody,
      previewUrl ? h('img', { class: 'thumb', src: previewUrl, alt: '' }) : null,
      h('span', { class: 'file-name' }, file.name),
      h('button', { class: 'link', type: 'button', onclick: () => choose(null) }, T.new.removeFile),
    )
  }
  renderDrop()

  // Pegar una imagen o un archivo con el panel enfocado. El texto pegado sigue normal.
  function onPaste(event) {
    const pasted = event.clipboardData?.files?.[0]
    if (pasted) {
      event.preventDefault()
      choose(pasted)
    }
  }
  document.addEventListener('paste', onPaste)

  const what = h('textarea', {
    class: 'input', id: 'what', rows: 3, maxlength: 4000, placeholder: T.new.whatPlaceholder,
  })
  const examples = h(
    'div',
    { class: 'examples' },
    T.new.examples.map((text) =>
      h('button', { class: 'chip', type: 'button', onclick: () => ((what.value = text), what.focus()) }, text),
    ),
  )

  const error = h('p', { class: 'error', role: 'alert' })
  const button = h('button', { class: 'button primary', type: 'submit' }, T.new.button)

  async function submit(event) {
    event.preventDefault()
    const requestText = what.value.trim()
    if (!requestText) {
      error.textContent = file ? T.new.needText : T.new.needList
      what.focus()
      return
    }
    error.textContent = ''
    button.disabled = true
    button.textContent = T.new.sending
    try {
      const businessName = who.value.trim()
      const created = await api.createTask({ businessName, requestText, file })
      store.setBusinessName(businessName)
      const preview = previewUrl
      previewUrl = null // ahora es de la pantalla «Leyendo»
      ctx.openTask(created.id, { preview })
    } catch (err) {
      error.textContent = err.message
      button.disabled = false
      button.textContent = T.new.button
    }
  }

  const recent = h('ul', { class: 'recent' })
  api.listTasks().then(
    (tasks) => {
      if (!tasks.length) return clear(recent, h('li', { class: 'muted' }, T.new.noRecent))
      clear(
        recent,
        tasks.map((task) =>
          h(
            'li',
            {},
            h(
              'button',
              { class: 'recent-item', type: 'button', onclick: () => ctx.openTask(task.id) },
              h('span', { class: 'recent-title' }, task.goal_summary || task.business_name || T.product),
              h('span', { class: 'recent-meta' }, T.taskStatus[task.status] ?? task.status),
              task.summary_line ? h('span', { class: 'recent-summary' }, task.summary_line) : null,
            ),
          ),
        ),
      )
    },
    () => recent.remove(),
  )

  root.append(
    h(
      'form',
      { class: 'screen', onsubmit: submit },
      h('h1', {}, T.new.title),
      initialError ? h('p', { class: 'notice bad' }, h('strong', {}, T.new.readFailed), ' ', initialError) : null,
      h('label', { class: 'label', for: 'who' }, T.new.who),
      who,
      drop,
      h('label', { class: 'label', for: 'what' }, T.new.what),
      what,
      examples,
      error,
      h('div', { class: 'actions' }, button),
    ),
    h('section', { class: 'screen' }, h('h2', {}, T.new.recent), recent),
  )

  return {
    destroy() {
      document.removeEventListener('paste', onPaste)
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    },
  }
}
