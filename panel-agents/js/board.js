// El tablero: lo que el agente pone y lee con las acciones del panel, y lo que
// la persona cambia en pantalla (quitar gente, aprobar, deshacer). Vive en
// deska.storage para que la página oculta que abre Deska al responder una
// llamada vea lo mismo que la persona. Todos los cambios pasan en fila, uno a
// la vez, y cada uno sube `revision`. Antes de reemplazar o vaciar el tablero
// se guarda una copia en 'previous' para poder deshacer.
//
// Aquí no se decide nada del encargo: el servidor de Ronda manda, y el agente
// solo copia lo que el servidor le contestó. Ver docs/41-panel-agentes.md.

const KEY = 'board'
const PREVIOUS = 'previous'
const MAX_EVENTS = 20

export const EMPTY = Object.freeze({
  task_id: '',
  business_name: '',
  goal_summary: '',
  stage: 'empty', // empty | review | approved | calling | done | cancelled
  approved: false,
  excluded: [],
  people: [],
  slots: [],
  summary_line: '',
  events: [],
  revision: 0,
})

/** Quién se llama: sin problema de la revisión y sin quitar por la persona. */
export function callablePeople(board) {
  return board.people.filter((p) => !p.issue && !board.excluded.includes(p.position))
}

export function createBoard(storage, onChange) {
  let board = EMPTY
  let hasPrevious = false
  let queue = Promise.resolve()

  /** Lee siempre lo guardado: otra copia del panel pudo cambiarlo. */
  async function load() {
    board = (await storage.get(KEY)) ?? EMPTY
    hasPrevious = Boolean(await storage.get(PREVIOUS))
    return board
  }

  async function save(next, { keepPrevious = false } = {}) {
    if (keepPrevious && board.stage !== 'empty') {
      await storage.set(PREVIOUS, board)
      hasPrevious = true
    }
    board = { ...next, revision: board.revision + 1 }
    await storage.set(KEY, board)
    onChange?.(board)
    return board
  }

  /** Corre un cambio en fila sobre lo último guardado. */
  function serial(work) {
    const run = queue.then(load).then(work)
    queue = run.catch(() => {})
    return run
  }

  const written = () => ({ ok: true, revision: String(board.revision) })
  const failed = (error) => ({ ok: false, error })

  // ---------- Acciones del agente ----------

  const actions = {
    async show_task(input) {
      const positions = input.people.map((p) => p.position)
      if (new Set(positions).size !== positions.length) return failed('invalid')
      const people = [...input.people]
        .sort((a, b) => a.position - b.position)
        .map((p) => ({
          position: p.position,
          name: p.name,
          phone_display: p.phone_display,
          original_label: p.original_label ?? '',
          issue: p.issue ?? '',
          status: p.issue ? 'excluded' : 'queued',
          detail: '',
        }))
      await save(
        {
          ...EMPTY,
          task_id: input.task_id,
          business_name: input.business_name ?? '',
          goal_summary: input.goal_summary ?? '',
          stage: 'review',
          people,
          slots: input.slots ?? [],
        },
        { keepPrevious: true },
      )
      return written()
    },

    async read_approval() {
      return {
        task_id: board.task_id,
        approved: board.approved,
        approved_count: board.approved ? callablePeople(board).length : 0,
        excluded_positions: board.approved ? [...board.excluded] : [],
      }
    },

    async update_rows(input) {
      if (board.stage === 'empty' || input.task_id !== board.task_id) return failed('not_found')
      const byPosition = new Map(board.people.map((p) => [p.position, p]))
      if (input.rows.some((row) => !byPosition.has(row.position))) return failed('invalid')
      const changes = new Map(input.rows.map((row) => [row.position, row]))
      const people = board.people.map((p) => {
        const row = changes.get(p.position)
        return row
          ? { ...p, status: row.status, detail: row.detail ?? p.detail, answered: row.answered ?? (row.status === 'calling' && !!p.answered) }
          : p
      })
      const moving = board.stage === 'review' || board.stage === 'approved'
      await save({
        ...board,
        people,
        stage: input.task_status ?? (moving ? 'calling' : board.stage),
        summary_line: input.summary_line ?? board.summary_line,
        events: [...(input.events ?? []).slice().reverse(), ...board.events].slice(0, MAX_EVENTS),
      })
      return written()
    },

    async read_task() {
      return {
        task_id: board.task_id,
        business_name: board.business_name,
        goal_summary: board.goal_summary,
        stage: board.stage,
        approved: board.approved,
        excluded_positions: [...board.excluded],
        people: board.people.map(({ position, name, phone_display, status, detail }) => ({
          position, name, phone_display, status, detail,
        })),
        summary_line: board.summary_line,
        events: [...board.events],
      }
    },

    async clear_task() {
      await save(EMPTY, { keepPrevious: true })
      return written()
    },
  }

  return {
    get current() {
      return board
    },
    get hasPrevious() {
      return hasPrevious
    },
    load: () => serial(() => board),

    /** Responde una acción del agente. Una acción desconocida no cambia nada. */
    run(action, input) {
      const handler = actions[action]
      if (!handler) return Promise.resolve(failed('invalid'))
      return serial(() => handler(input ?? {}))
    },

    // ---------- Lo que hace la persona en pantalla ----------

    toggle(position) {
      return serial(() => {
        if (board.stage !== 'review') return board
        const excluded = board.excluded.includes(position)
          ? board.excluded.filter((p) => p !== position)
          : [...board.excluded, position].sort((a, b) => a - b)
        return save({ ...board, excluded })
      })
    },

    approve() {
      return serial(() => {
        if (board.stage !== 'review' || !callablePeople(board).length) return board
        return save({ ...board, stage: 'approved', approved: true })
      })
    },

    /** Antes de que empiecen las llamadas, la aprobación se puede retirar. */
    unapprove() {
      return serial(() => {
        if (board.stage !== 'approved') return board
        return save({ ...board, stage: 'review', approved: false })
      })
    },

    /** Cambia el tablero por el que había antes del último reemplazo o vaciado. */
    undo() {
      return serial(async () => {
        const previous = await storage.get(PREVIOUS)
        if (!previous) return board
        const current = board
        await save(previous)
        if (current.stage === 'empty') {
          await storage.remove(PREVIOUS)
          hasPrevious = false
        } else {
          await storage.set(PREVIOUS, current)
        }
        return board
      })
    },
  }
}
