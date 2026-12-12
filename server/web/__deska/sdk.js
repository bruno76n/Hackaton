// SDK de Deska para la app web de Ronda. En Deska, /__deska/sdk.js lo pone la
// app; en la web lo sirve el servidor de Ronda desde aquí. Implementa solo lo
// que usa el panel (panel/js), con el mismo contrato, para que el código del
// panel no se ramifique: ready, setTitle, storage, files.save, notify, visible,
// theme y on('visibility' | 'theme'). `deska.host` dice dónde corre.
;(() => {
  const listeners = {}
  const emit = (name, payload) => (listeners[name] || []).forEach((fn) => fn(payload))
  const THEME_KEY = 'ronda:theme'

  // Tema: el que eligió la persona (se recuerda) o el del sistema.
  const system = matchMedia('(prefers-color-scheme: dark)')
  const saved = () => {
    try {
      return localStorage.getItem(THEME_KEY)
    } catch {
      return null
    }
  }
  const mode = () => saved() || (system.matches ? 'dark' : 'light')
  system.addEventListener('change', () => {
    if (!saved()) emit('theme', deska.theme = { mode: mode(), tokens: {} })
  })

  document.addEventListener('visibilitychange', () => {
    deska.visible = document.visibilityState === 'visible'
    emit('visibility', { visible: deska.visible, idle: false })
  })

  const store = {
    async get(key) {
      try {
        const raw = localStorage.getItem(`ronda:${key}`)
        return raw === null ? null : JSON.parse(raw)
      } catch {
        return null
      }
    },
    async set(key, value) {
      try {
        localStorage.setItem(`ronda:${key}`, JSON.stringify(value))
      } catch {
        // Sin almacenamiento (modo privado): se olvida al recargar.
      }
      return true
    },
    async remove(key) {
      try {
        localStorage.removeItem(`ronda:${key}`)
      } catch {
        // Igual que arriba.
      }
      return true
    },
  }

  const deska = {
    host: 'web',
    visible: document.visibilityState === 'visible',
    theme: { mode: mode(), tokens: {} },
    async ready() {
      return {
        panel: { id: 'ronda', name: 'Ronda', version: null, dev: false },
        place: 'panel',
        theme: deska.theme,
        visibility: { visible: deska.visible, idle: false },
        permissions: ['notify'],
        declined: [],
        locale: navigator.language || 'es-MX',
      }
    },
    async setTitle(title) {
      document.title = title && title !== 'Ronda' ? `${title} · Ronda` : 'Ronda'
      return true
    },
    storage: store,
    files: {
      // En la web no hay diálogo de Deska: se descarga.
      async save(blob, name) {
        const url = URL.createObjectURL(blob)
        const link = Object.assign(document.createElement('a'), { href: url, download: name || 'archivo' })
        document.body.append(link)
        link.click()
        link.remove()
        setTimeout(() => URL.revokeObjectURL(url), 1000)
        return true
      },
    },
    // Aviso del sistema solo si la pestaña no se ve y ya hay permiso; nunca se pide aquí.
    async notify({ title, body }) {
      if (document.visibilityState === 'visible') return true
      if ('Notification' in window && Notification.permission === 'granted') new Notification(title, { body: body || '' })
      return true
    },
    /** Exclusivo de la web: la persona cambia el tema con el botón de la barra lateral. */
    setTheme(next) {
      try {
        localStorage.setItem(THEME_KEY, next)
      } catch {
        // Igual que arriba.
      }
      deska.theme = { mode: next, tokens: {} }
      emit('theme', deska.theme)
    },
    on(name, fn) {
      ;(listeners[name] ||= []).push(fn)
      return () => (listeners[name] = listeners[name].filter((f) => f !== fn))
    },
  }
  window.deska = deska
})()
