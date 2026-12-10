// Todos los textos del panel en un solo lugar (ver docs/31-diseno-y-textos.md).
// Los textos que arma el servidor (estados de cada persona, eventos, resumen y
// mensajes de error) llegan ya listos y no se repiten aquí.

export const T = {
  product: 'Ronda',

  access: {
    title: 'Ronda',
    text: 'Escribe el código de acceso del demo.',
    field: 'Código de acceso',
    button: 'Entrar',
    wrong: 'Ese código no funciona. Revísalo con quien te lo dio.',
  },

  new: {
    title: '¿A quién le llamamos?',
    who: '¿Quién llama?',
    whoPlaceholder: 'Consultorio de la Dra. Ana Ruiz',
    drop: 'Suelta aquí la foto de tu agenda, un Excel o un CSV',
    pick: 'o elige un archivo',
    removeFile: 'Quitar',
    what: '¿Qué necesitas?',
    whatPlaceholder: 'Escríbelo como se lo dirías a tu recepcionista.',
    examples: [
      'La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a 7.',
      'Confírmales la cita de mañana.',
      'Avísales que su pedido ya está listo y que pasen antes de las 8.',
    ],
    button: 'Preparar',
    sending: 'Subiendo…',
    needText: 'Escribe qué necesitas.',
    needList: 'Suelta la lista o escríbela en «¿Qué necesitas?».',
    recent: 'Encargos recientes',
    noRecent: 'Todavía no hay encargos.',
    readFailed: 'No se pudo leer la lista',
  },

  reading: {
    title: 'Leyendo tu lista…',
    text: 'Esto tarda unos segundos.',
  },

  review: {
    title: 'Revisa antes de llamar',
    goal: 'El encargo',
    notes: 'Para revisar',
    columns: { include: 'Llamar', name: 'Nombre', phone: 'Teléfono', at: 'Cita' },
    issues: {
      missing_name: 'Falta el nombre',
      invalid_phone: 'Teléfono incompleto',
      duplicate_phone: 'Teléfono repetido',
      do_not_call: 'Pidió que no le llamen',
      not_allowed_in_safe_mode: 'En el demo solo se llama a números autorizados',
    },
    slots: 'Horarios para mover',
    noSlots: 'Sin horarios. Agrega al menos uno para poder mover citas.',
    addSlot: 'Agregar horario',
    removeSlot: 'Quitar',
    instructions: 'Lo que va a decir la llamada',
    saving: 'Guardando…',
    saved: 'Guardado',
    call: (n) => (n === 1 ? 'Llamar a 1 persona' : `Llamar a ${n} personas`),
    confirm: (n) =>
      n === 1 ? 'Se va a hacer 1 llamada real. ¿Seguimos?' : `Se van a hacer ${n} llamadas reales. ¿Seguimos?`,
    confirmYes: 'Sí, llamar',
    confirmNo: 'Todavía no',
    discard: 'Descartar encargo',
    discardConfirm: '¿Descartar este encargo? No se hará ninguna llamada.',
    discardYes: 'Sí, descartar',
    discardNo: 'Volver',
  },

  live: {
    title: 'Llamando',
    calling: (n) => `${n} en llamada`,
    done: (n) => (n === 1 ? '1 lista' : `${n} listas`),
    noAnswer: (n) => `${n} sin contestar`,
    waiting: (n) => `${n} en espera`,
    events: 'Lo que va pasando',
    stop: 'Detener las que faltan',
    stopConfirm: '¿Detener las llamadas que faltan? Las que están en curso terminan solas.',
    stopYes: 'Sí, detener',
    stopNo: 'Seguir llamando',
  },

  result: {
    title: 'Listo',
    stoppedTitle: 'Detenido',
    save: 'Guardar lista',
    saved: 'Lista guardada',
    saveFocus: 'Haz clic en el panel y vuelve a guardar.',
    fileName: 'ronda-resultado.csv',
    again: 'Nuevo encargo',
    notifyTitle: 'Ronda terminó',
  },

  // Estado de un encargo en «Encargos recientes» y en el título del panel.
  taskStatus: {
    reading: 'Leyendo',
    read_failed: 'No se pudo leer',
    review: 'Por revisar',
    calling: 'Llamando',
    done: 'Listo',
    cancelled: 'Detenido',
  },

  offline: 'Sin conexión, reintentando…',
  retry: 'Reintentar',
  errors: {
    network: 'No hay conexión con Ronda. Revisa tu internet e intenta de nuevo.',
    server: 'Algo falló de nuestro lado. Intenta de nuevo en un momento.',
  },
}
