// Sondeo del encargo abierto: cada 2 s mientras el panel se ve (cada 1 s si
// `fast()` dice que hay llamadas en vivo), se pausa cuando Deska lo oculta y,
// al volver, pide de inmediato. Si falla la red, espera cada vez más (hasta
// 10 s) y avisa con onOffline (docs/30-panel-deska.md).

const INTERVAL_MS = 2000
const LIVE_INTERVAL_MS = 1000
const MAX_BACKOFF_MS = 10000

export function createPoller(tick, { onOffline, fast = () => false }) {
  let timer = null
  let running = false
  let busy = false
  let delay = INTERVAL_MS

  async function run() {
    timer = null
    if (!running || busy) return
    if (!deska.visible) return // al volver a verse, el evento visibility lo reanuda
    busy = true
    try {
      await tick()
      delay = fast() ? LIVE_INTERVAL_MS : INTERVAL_MS
      onOffline(false)
    } catch (err) {
      if (err.code !== 'network') console.warn('sondeo falló:', err.code)
      delay = Math.min(delay * 2, MAX_BACKOFF_MS)
      onOffline(true)
    } finally {
      busy = false
    }
    schedule(delay)
  }

  function schedule(ms) {
    if (!running) return
    clearTimeout(timer)
    timer = setTimeout(run, ms)
  }

  deska.on('visibility', ({ visible }) => {
    if (visible) schedule(0)
  })

  return {
    start() {
      if (running) return
      running = true
      delay = INTERVAL_MS
      schedule(0)
    },
    stop() {
      running = false
      clearTimeout(timer)
      timer = null
    },
  }
}
