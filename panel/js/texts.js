// Todos los textos de Ronda en un solo lugar, con las palabras de la maqueta y de
// docs/32-diseno.md. Lo que arma el servidor (estado de cada persona, eventos,
// resumen, etiquetas de horario y mensajes de error) llega listo y no se repite aquí.

const plural = (n, one, many) => (n === 1 ? `1 ${one}` : `${n} ${many}`)

export const T = {
  product: 'Ronda',
  brand: 'ronda',

  shell: {
    newRound: 'Nueva ronda',
    newShort: 'Nueva',
    rounds: 'Tus rondas',
    noRounds: 'Todavía no hay rondas.',
    logout: 'Salir',
    close: 'Cerrar',
    toLight: 'Cambiar a tema claro',
    toDark: 'Cambiar a tema oscuro',
    // Meta de cada ronda en la lista: «Hoy, llamando», «Vie 11 dic, De 7: 7 avisados.»
    status: {
      reading: 'leyendo la lista',
      read_failed: 'no se pudo leer',
      review: 'por revisar',
      calling: 'llamando',
      done: 'terminada',
      cancelled: 'detenida',
    },
    today: 'Hoy',
  },

  access: {
    tag: 'Das tu lista y lo que necesitas. Te regresamos la lista trabajada.',
    field: 'Código de acceso',
    placeholder: 'Escribe tu código',
    button: 'Entrar',
    help: '¿No tienes código? Pídeselo a quien te invitó.',
    wrong: 'Ese código no funciona. Revísalo con quien te lo dio.',
    // Lista de ejemplo ya trabajada: [nombre, marca, resultado, ¿resultado en negritas?]
    sample: [
      ['Ana López', 'g', 'Jue 17, 4:00 pm', true],
      ['Luis Hernández', 'g', 'Vie 18, 5:30 pm', true],
      ['Sofía Torres', 'strike', 'Canceló', false],
      ['Marta Gómez', 's', 'Le dejamos recado', false],
      ['Pedro Sánchez', 'p', 'Falta un dígito en su teléfono', false],
    ],
    sampleCaption: 'Así regresa una agenda cuando la doctora no puede ir.',
  },

  new: {
    question: '¿Qué necesitas que hagamos con tu lista?',
    placeholder: 'Por ejemplo: confirma las citas de mañana.',
    ideas: 'Ideas:',
    examples: [
      'La doctora no viene hoy. Pásalos al jueves o viernes en la tarde.',
      'Confirma las citas de mañana.',
      'Avisa que el lunes no abrimos.',
    ],
    list: 'Tu lista',
    dropTitle: 'Sube una foto de tu agenda, un Excel o un CSV',
    dropHint: 'Arrástrala aquí o pégala con Ctrl + V.',
    pick: 'Elegir archivo',
    sampleLink: 'Probar con una agenda de ejemplo',
    sampleFile: 'agenda-ejemplo.jpg',
    remove: 'Quitar',
    fileKind: { image: 'Foto de tu agenda', sheet: 'Hoja de cálculo', csv: 'Archivo CSV', other: 'Archivo' },
    from: 'Llamamos de parte de',
    fromPlaceholder: 'Consultorio de la Dra. Ana Ruiz',
    read: 'Leer lista',
    reading: 'Subiendo…',
    readHint: 'Primero te enseñamos lo que leímos. No llamamos a nadie hasta que tú lo digas.',
    missing: {
      request: 'qué necesitas',
      list: 'tu lista',
      from: 'de parte de quién llamamos',
      say: (parts) => `Para leer falta: ${parts.length > 1 ? `${parts.slice(0, -1).join(', ')} y ${parts.at(-1)}` : parts[0]}.`,
    },
    readFailed: 'No pudimos leer tu lista.',
    sampleFailed: 'No pudimos abrir la agenda de ejemplo. Intenta otra vez.',
  },

  review: {
    title: 'Revisa antes de llamar',
    reading: 'Leyendo tu lista…',
    read: (n, bad) =>
      bad === 0
        ? `Leímos ${plural(n, 'persona', 'personas')}. Todo listo para llamar.`
        : `Leímos ${plural(n, 'persona', 'personas')}. ${
            bad === 1
              ? 'A 1 le falta algo: corrígelo aquí o no le llamamos.'
              : `A ${bad} les falta algo: corrígelo aquí o no les llamamos.`
          }`,
    understood: 'Entendimos:',
    change: 'Cambiar',
    save: 'Guardar',
    cancel: 'Cancelar',
    photoMore: 'Ver foto completa',
    photoLess: 'Ver menos',
    callPerson: (name) => `Llamar a ${name}`,
    phoneLabel: (name) => `Teléfono de ${name}`,
    nameLabel: 'Nombre',
    phonePlaceholder: '10 dígitos',
    issues: {
      missing_name: 'Falta el nombre',
      invalid_phone: 'Al teléfono le falta algo',
      duplicate_phone: 'Tiene el mismo teléfono que otra persona',
      do_not_call: 'Pidió que no le llamen',
      not_allowed_in_safe_mode: 'En el demo solo llamamos a números autorizados',
    },
    noPhone: 'No viene teléfono en la lista',
    slots: 'Horarios que vamos a ofrecer',
    slotsHint: 'Cada horario se le da a una sola persona.',
    noSlots: 'Sin horarios. Agrega al menos uno para poder mover citas.',
    addSlot: 'Agregar horario',
    removeSlot: (label) => `Quitar ${label}`,
    script: 'Ver lo que va a decir la llamada',
    scriptHide: 'Ocultar lo que va a decir la llamada',
    back: 'Volver',
    rules: (hours, attempts) =>
      `Llamamos de ${hours}. A cada persona le marcamos máximo ${attempts === 2 ? 'dos veces' : attempts === 1 ? 'una vez' : `${attempts} veces`}.`,
    call: (n) => `Llamar a ${plural(n, 'persona', 'personas')}`,
    confirm: (n) => `¿Llamamos a ${plural(n, 'persona', 'personas')} ahora?`,
    confirmYes: 'Sí, llamar',
    confirmNo: 'Todavía no',
    saving: 'Guardando…',
    callIdle: 'Llamar',
    discardAsk: '¿Descartar esta ronda? No llamamos a nadie.',
    discardYes: 'Sí, descartar',
    discardNo: 'Todavía no',
    phoneFixed: 'Teléfono corregido',
    phoneFrom: (raw) => `En tu lista venía como ${raw}.`,
    slotWhen: 'Día y hora del horario nuevo',
    slotAdd: 'Agregar',
    goalLabel: 'Lo que entendimos',
  },

  live: {
    dialing: (n) => `Marcando a <b>${plural(n, 'persona', 'personas')}</b>.`,
    talking: (n, fin, total) =>
      `En llamada con <b>${plural(n, 'persona', 'personas')}</b>. ${fin ? `${fin} de ${total} listas.` : 'Ninguna lista todavía.'}`,
    progress: (fin, total) => `${fin} de ${total} listas.`,
    done: 'Terminamos.',
    stopped: 'Detuviste la ronda. Lo que alcanzamos a resolver ya está en tu lista.',
    stop: 'Detener llamadas',
    stopAsk: 'Las llamadas en curso terminan y ya no marcamos a nadie más.',
    stopYes: 'Detener',
    stopNo: 'Seguir',
    seeList: 'Ver lista trabajada',
    state: { queued: 'En cola', dialing: 'Marcando', talking: 'En llamada' },
    board: 'Horarios',
    boardHint: 'Un horario apartado ya no se le ofrece a nadie más.',
    skipped: (names, reason, n) => `No llamamos a ${names} porque ${reason}. ${n === 1 ? 'Te lo dejamos' : 'Te los dejamos'} en la lista.`,
    skippedReason: (n) => (n === 1 ? 'le falta algo en la lista' : 'les falta algo en la lista'),
    // Cuando todas las que no se llaman comparten el mismo motivo.
    skippedBecause: {
      no_phone: (n) => (n === 1 ? 'no viene su teléfono' : 'no vienen sus teléfonos'),
      invalid_phone: (n) => (n === 1 ? 'a su teléfono le falta algo' : 'a sus teléfonos les falta algo'),
      duplicate_phone: (n) => (n === 1 ? 'su teléfono se repite en la lista' : 'sus teléfonos se repiten en la lista'),
      missing_name: (n) => (n === 1 ? 'le falta el nombre' : 'les falta el nombre'),
      do_not_call: (n) => (n === 1 ? 'pidió que no le llamen' : 'pidieron que no les llamen'),
      not_allowed_in_safe_mode: () => 'en el demo solo llamamos a números autorizados',
      removed: (n) => (n === 1 ? 'la quitaste de la lista' : 'las quitaste de la lista'),
    },
    duration: (s) => (s >= 60 ? `${Math.floor(s / 60)} min ${s % 60} s` : `${s} s`),
  },

  result: {
    removed: (names) => `No llamamos a ${names.length > 1 ? `${names.slice(0, -1).join(', ')} ni a ${names.at(-1)}` : names[0]}: ${names.length > 1 ? 'las quitaste' : 'la quitaste'} de la lista.`,
    title: 'Lista trabajada',
    newRound: 'Nueva ronda',
    save: 'Guardar lista',
    saved: 'Lista guardada',
    saveFocus: 'Haz clic en el panel y vuelve a guardar.',
    fileName: 'lista-trabajada.csv',
    calendar: 'Agregar a mi calendario',
    calendarSaved: 'Listo para tu calendario',
    calendarFileName: 'citas-movidas.ics',
    asked: (text) => `Pediste: ${text}`,
    yours: 'Te tocan a ti',
    done: 'Listos',
    doneHint: 'Toca una persona para ver la llamada.',
    none: 'Sin respuesta',
    empty: 'Nada pendiente.',
    cols: { person: 'Persona', original: 'Cita original', outcome: 'Quedó' },
    callTo: (phone) => `Llamada a ${phone}`,
    lasted: (d) => `Duró ${d}.`,
    notCalled: 'No le llamamos.',
    notifyTitle: 'Ronda terminó',
  },

  offline: 'Sin conexión, reintentando…',
  retry: 'Reintentar',
  errors: {
    network: 'No hay conexión con Ronda. Revisa tu internet e intenta de nuevo.',
    server: 'Algo falló de nuestro lado. Intenta de nuevo en un momento.',
  },
}
