# Diseño y textos

> **Todo lo visual vive ahora en [32-diseno.md](32-diseno.md)** (diseño v2, app web y
> panel). Lo de abajo sigue valiendo solo para textos que 32 no cambie.

> **Qué cubre:** el estilo visual del panel y todos sus textos.
> **Se construye en:** F3 y F4.
> **Se conecta con:** [panel de Deska](30-panel-deska.md), [flujo](03-flujo.md)
> (estados), [principios](01-principios.md).

## Estilo

- **Nativo de Deska.** Fondo, texto, bordes y foco con los tokens
  `var(--deska-*)` (ver la página de tokens de tema de la documentación).
  Así se ve bien en tema claro y oscuro, que la revisión de Deska exige.
- **Un solo acento:** morado `#7C3AED`, solo en el botón principal, el
  foco y la fila que está en llamada. Todo lo demás, neutro.
- **Pastillas de estado** con colores de significado, suaves, mezclados con
  el fondo (`color-mix`) para que funcionen en los dos temas:
  verde (confirmó, movida, avisada), morado (llamando), ámbar (recado, no
  contestó, sin horario), rojo (canceló, no se pudo, no quiere llamadas),
  gris (en espera, no se llama).
- **Abierto y limpio:** una columna, buen aire, tipografía clara, tabla sin
  bordes pesados. Sin tarjetas de plantilla, sin burbujas o etiquetas sobre
  los títulos, sin emojis, sin íconos de «IA» ni destellos, sin botones de
  play. Que parezca una herramienta seria, no un demo genérico de IA.
- **Movimiento mínimo:** la fila en llamada lleva una onda sutil (tres
  barritas que suben y bajan, en CSS). Los cambios de estado entran con un
  fundido corto. Respetar `prefers-reduced-motion`.
- **Números y horas** siempre como vienen del servidor (`label`), en
  español: «jueves 17, 5:00 pm», «33 1234 5678».

## Dónde viven los textos

- Textos del panel: `panel/js/texts.js` (un solo objeto).
- Textos que arma el servidor (eventos, etiquetas de estado, mensajes de
  error, resumen): `server/app/core/messages.py`.

## Voz

Español de México, de tú con quien usa el panel. Frases cortas. Sin
palabras técnicas: nada de «prompt», «agente», «webhook», «API» en la
interfaz (se dice «la llamada», «Ronda»).

## Textos del panel (`texts.js`)

**Acceso**
- Título: «Ronda»
- Texto: «Escribe el código de acceso del demo.»
- Campo: «Código de acceso» · Botón: «Entrar»
- Error: «Ese código no funciona. Revísalo con quien te lo dio.»

**Nuevo encargo**
- Título: «¿A quién le llamamos?»
- «¿Quién llama?» · ejemplo: «Consultorio de la Dra. Ana Ruiz»
- Zona de archivo: «Suelta aquí la foto de tu agenda, un Excel o un CSV» ·
  «o elige un archivo»
- «¿Qué necesitas?» · ejemplo: «Escríbelo como se lo dirías a tu
  recepcionista.»
- Ejemplos para tocar:
  - «La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a 7.»
  - «Confírmales la cita de mañana.»
  - «Avísales que su pedido ya está listo y que pasen antes de las 8.»
- Botón: «Preparar»
- «Encargos recientes»

**Leyendo**
- «Leyendo tu lista…» · «Esto tarda unos segundos.»

**Revisar**
- Título: «Revisa antes de llamar»
- Columnas: «Llamar», «Nombre», «Teléfono», «Cita»
- Problemas: «Teléfono incompleto», «Teléfono repetido», «Falta el nombre»,
  «En el demo solo se llama a números autorizados»
- Horarios: «Horarios para mover» · «Agregar horario» · «Quitar»
- «Lo que va a decir la llamada» (desplegable con las instrucciones)
- Botón: «Llamar a {n} personas»
- Diálogo: «Se van a hacer {n} llamadas reales. ¿Seguimos?» · «Sí, llamar» ·
  «Todavía no»
- Botón secundario: «Descartar encargo» → «¿Descartar este encargo? No se
  hará ninguna llamada.» · «Sí, descartar» · «Volver»

**En vivo**
- Título: «Llamando»
- Contadores: «{n} en llamada» · «{n} listas» · «{n} sin contestar»
- Contador extra mientras hay cola: «{n} en espera»
- Botón secundario: «Detener las que faltan» → «¿Detener las llamadas que
  faltan? Las que están en curso terminan solas.» · «Sí, detener» · «Seguir
  llamando»
- Aviso de red: «Sin conexión, reintentando…»

**Resultado**
- Título: «Listo» («Detenido» si se canceló)
- La frase de resumen que manda el servidor.
- Botones: «Guardar lista» · «Nuevo encargo»
- Aviso de Deska: título «Ronda terminó», cuerpo: el resumen.

## Textos del servidor (`messages.py`)

**Estado de cada persona (`status_label`)**

| Estado | Texto |
|---|---|
| `excluded` | No se llama |
| `queued` | En espera |
| `calling` | Llamando |
| `confirmed` | Confirmó |
| `rescheduled` | Movida |
| `cancelled` | Canceló |
| `notified` | Avisada |
| `no_slot` | Sin horario |
| `wrong_person` | Recado con otra persona |
| `do_not_call` | No quiere llamadas |
| `other` | Ver nota |
| `voicemail` | Recado en buzón |
| `no_answer` | No contestó |
| `failed` | No se pudo llamar |

**Eventos** (`{nombre}` es el primer nombre)
- «Llamando a {nombre}…»
- «{nombre} confirmó su cita»
- «{nombre} pasó al {horario}»
- «{nombre} canceló su cita»
- «{nombre} recibió el aviso»
- «{nombre} no encontró horario: {nota}»
- «Contestó otra persona por {nombre}; se dejó recado»
- «{nombre} pidió que no le llamen»
- «{nombre}: {nota}»
- «{nombre} no contestó · se dejó recado en buzón»
- «{nombre} no contestó»
- «No se pudo llamar a {nombre}»
- «Listo: {resumen}»

**Resumen** (solo las partes que no sean cero, en este orden)
«De {total}: {n} confirmadas, {n} movidas, {n} avisadas, {n} cancelaron,
{n} sin horario, {n} con recado, {n} sin contestar, {n} no se pudieron
llamar.»
