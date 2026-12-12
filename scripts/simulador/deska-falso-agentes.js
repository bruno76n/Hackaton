// SDK de Deska falso para el panel «Ronda para agentes». Imita lo que dice «MCP para paneles»:
// - agent.action se guarda hasta que haya listener; 30 s para responder.
// - la entrada se revisa contra el esquema input antes de llegar a la página;
// - una escritura solo puede responder {ok, revision?, error?}; una lectura, lo que
//   permite su output (si no, invalid_args y la llamada sigue esperando);
// - sin permiso agent: respond/offer fallan con permission_denied y no llegan llamadas.
// Parámetros de la URL: theme=dark|light, perm=off, place=connector, mcp=off.
(() => {
  const q = new URLSearchParams(location.search)
  const mode = q.get('theme') || 'dark'
  const permOn = q.get('perm') !== 'off'
  const place = q.get('place') || 'panel'
  const themes = {
    dark: { '--deska-bg': 'rgb(24, 24, 27)', '--deska-surface': 'rgb(33, 33, 37)', '--deska-surface-raised': 'rgb(42, 42, 47)', '--deska-text': 'rgb(236, 236, 239)', '--deska-text-secondary': 'rgb(166, 166, 176)', '--deska-text-tertiary': 'rgb(115, 115, 125)', '--deska-accent': 'rgb(230, 107, 79)', '--deska-on-accent': 'rgb(255,255,255)', '--deska-border': 'rgb(50, 50, 56)', '--deska-focus': 'rgb(124, 58, 237)', '--deska-danger': 'rgb(229, 72, 77)', '--deska-success': 'rgb(48, 164, 108)', '--deska-font-ui': 'Inter, system-ui, sans-serif', '--deska-font-mono': 'monospace', '--deska-radius': '10px', '--deska-radius-small': '6px' },
    light: { '--deska-bg': 'rgb(250, 249, 247)', '--deska-surface': 'rgb(255, 255, 255)', '--deska-surface-raised': 'rgb(255, 255, 255)', '--deska-text': 'rgb(28, 28, 30)', '--deska-text-secondary': 'rgb(90, 90, 98)', '--deska-text-tertiary': 'rgb(140, 140, 148)', '--deska-accent': 'rgb(230, 107, 79)', '--deska-on-accent': 'rgb(255,255,255)', '--deska-border': 'rgb(228, 226, 222)', '--deska-focus': 'rgb(124, 58, 237)', '--deska-danger': 'rgb(206, 44, 49)', '--deska-success': 'rgb(24, 121, 78)', '--deska-font-ui': 'Inter, system-ui, sans-serif', '--deska-font-mono': 'monospace', '--deska-radius': '10px', '--deska-radius-small': '6px' },
  }
  for (const [k, v] of Object.entries(themes[mode])) document.documentElement.style.setProperty(k, v)
  document.documentElement.style.colorScheme = mode

  const listeners = {}
  const buffered = {}
  const emit = (name, payload) => {
    if (listeners[name]?.length) listeners[name].forEach((fn) => queueMicrotask(() => fn(payload)))
    else (buffered[name] ||= []).push(payload)
  }
  const mem = JSON.parse(localStorage.getItem('fake-deska-agent') || '{}')
  const persist = () => localStorage.setItem('fake-deska-agent', JSON.stringify(mem))
  const err = (code) => Object.assign(new Error(code), { code })

  // ---------- Esquemas ----------
  function check(schema, value, path = '$') {
    const t = schema.type
    if (t === 'object') {
      if (typeof value !== 'object' || value === null || Array.isArray(value)) return `${path}: no es objeto`
      for (const k of Object.keys(value)) if (!(k in (schema.properties || {}))) return `${path}.${k}: propiedad desconocida`
      for (const r of schema.required || []) if (!(r in value)) return `${path}.${r}: falta`
      for (const [k, v] of Object.entries(value)) { const e = check(schema.properties[k], v, `${path}.${k}`); if (e) return e }
    } else if (t === 'string') {
      if (typeof value !== 'string') return `${path}: no es texto`
      if (value.length > schema.maxLength) return `${path}: más de ${schema.maxLength}`
      if (schema.enum && !schema.enum.includes(value)) return `${path}: fuera de enum`
    } else if (t === 'integer' || t === 'number') {
      if (typeof value !== 'number' || (t === 'integer' && !Number.isInteger(value))) return `${path}: no es ${t}`
      if (schema.minimum !== undefined && value < schema.minimum) return `${path}: menor que mínimo`
      if (schema.maximum !== undefined && value > schema.maximum) return `${path}: mayor que máximo`
    } else if (t === 'boolean') {
      if (typeof value !== 'boolean') return `${path}: no es booleano`
    } else if (t === 'array') {
      if (!Array.isArray(value)) return `${path}: no es arreglo`
      if (value.length > schema.maxItems) return `${path}: más de ${schema.maxItems}`
      for (let i = 0; i < value.length; i++) { const e = check(schema.items, value[i], `${path}[${i}]`); if (e) return e }
    }
    return null
  }
  const WRITE_KEYS = new Set(['ok', 'revision', 'error'])
  function checkWrite(r) {
    if (typeof r !== 'object' || r === null) return 'no es objeto'
    for (const k of Object.keys(r)) if (!WRITE_KEYS.has(k)) return `clave ${k} no permitida`
    if (typeof r.ok !== 'boolean') return 'ok no es booleano'
    if (r.revision !== undefined && !/^[A-Za-z0-9._-]{1,64}$/.test(r.revision)) return 'revision inválida'
    if (r.error !== undefined && (r.ok || !['invalid', 'conflict', 'not_found', 'failed'].includes(r.error))) return 'error inválido'
    return null
  }

  const manifest = fetch('panel.json').then((r) => r.json())
  const pending = new Map()
  let nextCall = 1
  window.__deskaLog = []
  window.__emit = emit

  /** Lo que haría Deska cuando un agente llama una acción. */
  window.__agentCall = async (action, input) => {
    if (!permOn) return { rejected: 'permission_denied' }
    const def = (await manifest).agent.actions.find((a) => a.name === action)
    if (!def) return { rejected: 'unknown_action' }
    const bad = check(def.input, input)
    if (bad) return { rejected: 'invalid_input', detail: bad }
    const callId = `c${nextCall++}`
    return new Promise((resolve) => {
      const timer = setTimeout(() => (pending.delete(callId), resolve({ rejected: 'panel_timeout' })), 30000)
      pending.set(callId, { def, resolve: (v) => (clearTimeout(timer), resolve(v)) })
      emit('agent.action', { callId, action, input })
    })
  }

  window.deska = {
    place: null,
    ready: async () => {
      window.deska.place = place
      const init = { panel: { id: 'dev-x', name: 'Ronda para agentes', version: null, dev: true }, place, theme: { mode, tokens: themes[mode] }, visibility: { visible: place !== 'connector', idle: false }, permissions: permOn ? ['agent'] : [], declined: permOn ? [] : ['agent'], locale: 'es-MX', frames: { panel: 0, extras: 0 }, agent: { tasks: permOn && q.get('mcp') !== 'off' ? 1 : 0 } }
      if (permOn) setTimeout(() => emit('agent.connected', { tasks: init.agent.tasks }), 50)
      return init
    },
    storage: {
      get: async (k) => (k in mem ? structuredClone(mem[k]) : null),
      set: async (k, v) => { mem[k] = structuredClone(v); persist(); return true },
      remove: async (k) => { delete mem[k]; persist(); return true },
    },
    setTitle: async (t) => { if (t.length > 60) throw err('invalid_args'); window.__deskaLog.push(['title', t]); return true },
    agent: {
      respond: async (callId, result) => {
        if (!permOn) throw err('permission_denied')
        const call = pending.get(callId)
        if (!call) throw err('invalid_args')
        const bad = call.def.kind === 'write' ? checkWrite(result) : check(call.def.output, result)
        if (bad) { window.__deskaLog.push(['respond-rejected', call.def.name, bad]); throw err('invalid_args') }
        pending.delete(callId)
        call.resolve({ result })
        return true
      },
      offer: async ({ text = '', files = [] } = {}) => {
        if (!permOn) throw err('permission_denied')
        window.__deskaLog.push(['offer', text])
        return Boolean(text || files.length)
      },
    },
    on: (name, fn) => {
      ;(listeners[name] ||= []).push(fn)
      for (const payload of buffered[name]?.splice(0) ?? []) queueMicrotask(() => fn(payload))
      return () => {}
    },
  }
})()
