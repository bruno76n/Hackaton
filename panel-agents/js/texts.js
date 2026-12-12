// Todos los textos que ve la persona en el tablero, en un solo lugar.
// Las etiquetas de estado son las mismas que usa el servidor de Ronda
// (server/app/core/messages.py), para que el tablero diga lo mismo que el panel
// «Ronda».

export const T = {
  empty: {
    title: 'Este tablero lo llenan tus agentes',
    lead: 'Pídele a una tarea de Claude Code con el MCP de Ronda que llame a tu lista. La lista aparece aquí para que la apruebes, y luego se va llenando con lo que contestó cada persona.',
    example: 'Por ejemplo: «La doctora no viene hoy, aquí está la foto de su agenda. Pásalos al jueves o viernes en la tarde. Usa Ronda y muéstramelo en Ronda para agentes».',
    undo: 'Recuperar lo que había',
  },
  noPermission:
    'Tus agentes no pueden usar este tablero porque su permiso está apagado. Enciéndelo en la página del panel, en el Marketplace de Deska, en Permisos.',
  mcpOff: 'El MCP de este panel está apagado: tus agentes no lo ven. Enciéndelo en Ajustes › Agentes › MCP de paneles.',
  review: {
    title: 'Por aprobar',
    lead: 'Tu agente preparó esta lista. Quita a quien no quieras llamar y aprueba. Nadie recibe una llamada hasta que apruebes.',
    columns: { include: 'Llamar', name: 'Nombre', phone: 'Teléfono', at: 'Cita' },
    slots: 'Horarios para ofrecer',
    approve: (n) => (n === 1 ? 'Aprobar 1 llamada' : `Aprobar ${n} llamadas`),
    confirm: (n) =>
      n === 1
        ? 'Tu agente va a llamar a 1 persona de verdad. ¿Aprobar?'
        : `Tu agente va a llamar a ${n} personas de verdad. ¿Aprobar?`,
    confirmYes: 'Sí, aprobar',
    confirmNo: 'Todavía no',
    issues: {
      missing_name: 'Falta el nombre',
      invalid_phone: 'Teléfono incompleto',
      duplicate_phone: 'Teléfono repetido',
      do_not_call: 'Pidió que no le llamen',
      not_allowed_in_safe_mode: 'En el demo solo se llama a números autorizados',
    },
  },
  approved: {
    title: 'Aprobada',
    lead: (n) =>
      n === 1 ? 'Tu agente puede llamar a 1 persona. Aquí verás cómo va.' : `Tu agente puede llamar a ${n} personas. Aquí verás cómo va.`,
    offered: 'Si tu agente no sigue solo, pulsa «Enviar a la tarea» arriba del panel.',
    offerText: (taskId, n, excluded) =>
      `Aprobé en el tablero la lista del encargo de Ronda ${taskId}: ${n === 1 ? '1 persona' : `${n} personas`} para llamar` +
      (excluded.length ? `; quité las posiciones ${excluded.join(', ')}.` : '.'),
    undo: 'Cambiar la lista',
  },
  live: {
    title: 'En vivo',
    done: 'Resultado',
    cancelled: 'Detenida',
    events: 'Lo último',
    dialing: (n) => `${n} marcando`,
    talking: (n) => `${n} en llamada`,
    dialingRow: 'Marcando',
    talkingRow: 'En llamada',
    skipped: (names) => `No se llama a ${names.length === 1 ? names[0] : `${names.slice(0, -1).join(', ')} ni a ${names.at(-1)}`}.`,
    finished: (n) => `${n} ${n === 1 ? 'lista' : 'listas'}`,
    noAnswer: (n) => `${n} sin contestar`,
    waiting: (n) => `${n} en espera`,
  },
  status: {
    excluded: 'No se llama',
    queued: 'En espera',
    calling: 'Llamando',
    confirmed: 'Confirmó',
    rescheduled: 'Movida',
    cancelled: 'Canceló',
    notified: 'Avisada',
    no_slot: 'Sin horario',
    wrong_person: 'Recado con otra persona',
    do_not_call: 'No quiere llamadas',
    other: 'Ver nota',
    voicemail: 'Recado en buzón',
    no_answer: 'No contestó',
    failed: 'No se pudo llamar',
  },
  titles: { review: 'Por aprobar', approved: 'Aprobada', calling: 'En vivo', done: 'Resultado', cancelled: 'Detenida' },
  undo: 'Deshacer',
}
