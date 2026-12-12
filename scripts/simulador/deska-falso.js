// SDK de Deska falso para el panel «Ronda», solo para probar fuera de Deska:
// temas claro y oscuro (?theme=), almacenamiento en localStorage, setTitle,
// notify y files.save. Lo que hace cada llamada queda en window.__deskaLog.
(() => {
  const mode = new URLSearchParams(location.search).get('theme') || 'dark'
  const themes = {
    dark: { '--deska-bg': 'rgb(24, 24, 27)', '--deska-surface': 'rgb(33, 33, 37)', '--deska-surface-raised': 'rgb(42, 42, 47)', '--deska-text': 'rgb(236, 236, 239)', '--deska-text-secondary': 'rgb(166, 166, 176)', '--deska-text-tertiary': 'rgb(115, 115, 125)', '--deska-accent': 'rgb(230, 107, 79)', '--deska-on-accent': 'rgb(255,255,255)', '--deska-border': 'rgb(50, 50, 56)', '--deska-focus': 'rgb(124, 58, 237)', '--deska-danger': 'rgb(229, 72, 77)', '--deska-success': 'rgb(48, 164, 108)', '--deska-font-ui': 'Inter, system-ui, sans-serif', '--deska-font-mono': 'monospace', '--deska-radius': '10px', '--deska-radius-small': '6px' },
    light: { '--deska-bg': 'rgb(250, 249, 247)', '--deska-surface': 'rgb(255, 255, 255)', '--deska-surface-raised': 'rgb(255, 255, 255)', '--deska-text': 'rgb(28, 28, 30)', '--deska-text-secondary': 'rgb(90, 90, 98)', '--deska-text-tertiary': 'rgb(140, 140, 148)', '--deska-accent': 'rgb(230, 107, 79)', '--deska-on-accent': 'rgb(255,255,255)', '--deska-border': 'rgb(228, 226, 222)', '--deska-focus': 'rgb(124, 58, 237)', '--deska-danger': 'rgb(206, 44, 49)', '--deska-success': 'rgb(24, 121, 78)', '--deska-font-ui': 'Inter, system-ui, sans-serif', '--deska-font-mono': 'monospace', '--deska-radius': '10px', '--deska-radius-small': '6px' },
  }
  for (const [k, v] of Object.entries(themes[mode])) document.documentElement.style.setProperty(k, v)
  document.documentElement.style.colorScheme = mode
  const listeners = {}
  const mem = JSON.parse(localStorage.getItem('fake-deska') || '{}')
  const persist = () => localStorage.setItem('fake-deska', JSON.stringify(mem))
  window.__deskaLog = []
  window.deska = {
    visible: true,
    ready: async () => ({ panel: { id: 'dev-x', name: 'Ronda', version: null, dev: true }, place: 'panel', theme: { mode, tokens: themes[mode] }, visibility: { visible: true, idle: false }, permissions: ['notify'], declined: [], locale: 'es-MX', frames: { panel: 0, extras: 0 } }),
    storage: {
      get: async (k) => (k in mem ? mem[k] : null),
      set: async (k, v) => { mem[k] = v; persist(); return true },
      remove: async (k) => { delete mem[k]; persist(); return true },
    },
    setTitle: async (t) => { window.__deskaLog.push(['title', t]); return true },
    notify: async (n) => { window.__deskaLog.push(['notify', n]); return true },
    files: { save: async (blob, name) => { window.__deskaLog.push(['save', name, await blob.text()]); return true } },
    on: (name, fn) => { (listeners[name] ||= []).push(fn); return () => {} },
  }
})()
