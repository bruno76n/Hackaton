# Diseño de Ronda (v2, aprobado por Bruno el 12 de diciembre)

> **Qué cubre:** la identidad visual, los componentes y cada pantalla de Ronda,
> igual para la app web y el panel de Deska.
> **Reemplaza:** la parte visual de `31-diseno-y-textos.md` (los textos de ahí
> siguen valiendo donde este documento no diga otra cosa).
> **Referencia que manda:** `referencias/diseno/maqueta-ronda.html`. Ábrela en el
> navegador y toca todo. Si este documento y la maqueta no coinciden, gana la
> maqueta. Los valores exactos (colores, tamaños, radios, tiempos) están en su
> `<style>`; cópialos de ahí, no los inventes.

## La idea en una frase

Ronda te regresa tu lista **trabajada**, como la agenda de una recepcionista
marcada con marcatextos. El marcatextos es la marca, el lenguaje de estados y
el único elemento llamativo. Todo lo demás es sobrio: tinta azul sobre blanco,
una sola letra, filas con renglones, sin tarjetas.

Ronda es un producto propio. No lleva nada de Dialmoose: ni el morado, ni su
letra, ni su nombre.

## Colores

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `--sheet` | `#FFFFFF` | `#121933` | fondo de la hoja (contenido) |
| `--side` | `#F3F5F9` | `#0D1329` | barra lateral, cajas suaves |
| `--side-hi` | `#E6EAF2` | `#1B2444` | elemento activo o hover en la barra |
| `--rule` | `#E0E6EF` | `#222C4E` | renglones y bordes |
| `--rule-2` | `#C7D0DF` | `#35416B` | bordes de botones y campos |
| `--ink` | `#131B3B` | `#ECEFF8` | texto principal |
| `--ink-2` | `#4F5979` | `#A8B1CB` | texto secundario |
| `--ink-3` | `#858EAA` | `#6D789A` | etiquetas y texto terciario |
| `--pen` | `#2743D6` | `#93A5FF` | solo el anillo de foco |
| `--yellow` | `#FFE53B` | `#FFE53B` | marcatextos: en llamada, apartado, marca |
| `--green` | `#5EEE9E` | `#58EA98` | marcatextos: resuelto, horario tomado |
| `--pink` | `#FF86CF` | `#FF7EC9` | marcatextos: te toca a ti |
| `--pencil` | `#D3D9E5` | `#3A4569` | marcatextos: sin respuesta |
| `--on-mark` | `#131B3B` | `#0D1329` | texto encima de un marcatextos en oscuro |
| `--btn` / `--btn-ink` | `#131B3B` / `#FFF` | `#ECEFF8` / `#0D1329` | botón principal |

En claro, los marcatextos usan `mix-blend-mode: multiply`; en oscuro van
normales y el texto encima cambia a `--on-mark`.

## Letra

Mona Sans variable (peso 200 a 900, ancho 75% a 125%), empaquetada en
`panel/fonts/` (licencia OFL en `panel/fonts/OFL.txt`). Nada de Google Fonts
ni CDN. Las `@font-face` ya están en `panel/fonts/fonts.css` (familia "Mona Sans").
El ancho es parte del diseño: la marca y los títulos van anchos.

| Uso | Tamaño | Ancho | Peso |
|---|---|---|---|
| Marca «ronda» (minúsculas) | 26 px en barra, 68 a 128 px en acceso | 125% | 880, letter-spacing -0.025em |
| Título de pantalla | clamp(26px, 2.6vw, 36px); 23 px en panel | 112% | 680 |
| El pedido (campo grande de «Nueva») | clamp(24px, 2.6vw, 36px); 23 px en panel | 110% | 620, renglones de libreta |
| Subtítulos de sección | 16 px | 108% | 680 |
| Cuerpo | 15 px / 1.5 | 100% | 430 |
| Nombres en listas | 16 a 17 px | 100% | 600 a 620 |
| Etiquetas y notas | 12.5 a 13.5 px, `--ink-3` | 100% | 430 a 600 |

Reglas:
- **No usar `tabular-nums`**: en Mona Sans cambia el cero por uno cruzado.
  Para que los cronómetros no brinquen, dales `min-width` y alinéalos a la derecha.
- Sin mayúsculas sostenidas, sin letra monoespaciada, sin palabras sueltas
  resaltadas en los títulos.

## El marcatextos

Es un trazo detrás del texto: bordes irregulares (`border-radius` asimétrico),
inclinado (`rotate(-0.7deg) skewX(-8deg)`), un poco más ancho que la palabra.
Aparece barriendo de izquierda a derecha (`clip-path` de `inset(0 100% 0 0)` a
`inset(0)`, 0.55 s, `cubic-bezier(.3,.75,.2,1)`). Detalle en las clases `.mk`,
`.mk.y`, `.mk.r`, `.mk.g/.p/.s` y `.strike` de la maqueta.

Cada color significa una sola cosa, en toda la interfaz:

| Marca | Significa | Estados de persona (`docs/03-flujo.md`) |
|---|---|---|
| Amarillo | está pasando ahora: en llamada, horario apartado | `calling` con `call_started_at` (ya contestó) |
| Verde | resuelto | `confirmed`, `rescheduled`, `notified` |
| Tachado a mano (trazo SVG que se dibuja) | resuelto, pero canceló o no quiere | `cancelled`, `do_not_call` |
| Rosa | te toca a ti | `excluded` con problema, `no_slot`, `wrong_person`, `other`, `failed` |
| Gris lápiz | sin respuesta | `voicemail`, `no_answer` |
| Sin marca | todavía no pasa nada | `queued`, `calling` sin `call_started_at` (marcando) |

Al pasar de amarillo a otro color, el nuevo color barre encima del amarillo y
el amarillo se desvanece (dos pseudoelementos, como en la maqueta).

El nombre de una persona `excluded` que el usuario quitó a propósito (sin
problema) va sin marca y en `--ink-3`.

## Componentes

- **Botones.** Principal: fondo `--btn`, texto `--btn-ink`, radio 10 px, alto 42
  (grande 50, chico 34). Secundario: transparente con borde `--rule-2`. Enlace:
  texto subrayado con `--rule-2` que pasa a `--ink` en hover. Ningún botón lleva
  flecha, emoji ni triángulo de play. Ningún botón existe sin hacer algo real.
- **Campos.** Radio 12, borde `--rule-2`, foco con borde `--ink` y halo de `--pen`.
  En la revisión, el nombre y el teléfono de cada fila son campos que **parecen
  texto** (sin borde hasta hover o foco) para poder corregirlos sin ruido.
- **Casilla de palomita.** Cuadro de 20 px con borde; marcada, una palomita de
  pluma que se dibuja y se sale un poco del cuadro (`.tick`). Deshabilitada,
  borde punteado.
- **Filas, no tarjetas.** Las listas empiezan con una línea de 1.5 px en `--ink`
  y cada fila termina en un renglón de 1 px `--rule`. Nada de tarjetas, sombras
  genéricas ni pastillas de colores.
- **Chips de horario** (revisión). Radio 8, borde `--rule-2`, con botón para
  quitar; «Agregar horario» con borde punteado.
- **Tablero de horarios** (en vivo). Una columna por día y una celda por horario
  (alto 40, radio 8). Libre: borde `--rule`, hora en `--ink-3`. Apartado: borde
  punteado `--ink` (en oscuro, `--yellow`), relleno amarillo e iniciales.
  Tomado: relleno verde con «Ana L.». Si alguien pide un horario apartado, la
  celda parpadea dos veces con un halo rosa (`.slot.nope`). Debajo: «Un horario
  apartado ya no se le ofrece a nadie más.»
- **Onda de actividad.** 22 barras de 3 px. Mientras la persona está en
  llamada se mueven; mientras se marca, una ondulación baja. **No es audio real**:
  es un indicador de que la llamada está viva. Nunca la llames «audio».
- **Confirmaciones en línea.** Ni `alert` ni `confirm` ni modales: la pregunta
  aparece en el mismo lugar del botón, con «Sí, …» y «Todavía no» o «Seguir».

## Las dos formas: app web y panel de Deska

El mismo `index.html`, el mismo CSS y el mismo JS.

- **App web** (servida por Railway en `/`): barra lateral de 256 px con la
  marca, «Nueva ronda», «Tus rondas» (los últimos encargos de `GET /v1/tasks`) y
  abajo el nombre del código de acceso, «Salir» y el botón de tema (sol o luna,
  se recuerda). Si el ancho baja de 760 px, la barra lateral se vuelve la barra
  de arriba del panel.
- **Panel de Deska**: siempre la forma compacta. Arriba la marca chica, «Tus
  rondas» (abre una hoja con la misma lista) y «Nueva». El tema sigue al de
  Deska (oscuro si el token `--deska-bg` es oscuro); no lleva botón de tema.
- El contenido usa container queries: con más de 700 px de ancho el tablero de
  horarios va a la derecha de la lista; con menos, debajo.

## Pantallas

Los textos de abajo son los de la pantalla. Lo que viene del servidor
(`status_label`, `summary_line`, `goal_summary`, etiquetas de horario, textos de
eventos) se pinta tal cual: el panel no formatea fechas ni redacta resultados.

### Acceso
Izquierda: la marca enorme con su marcatextos (en oscuro el marcatextos cubre
toda la marca y las letras van en `--on-mark`), «Das tu lista y lo que
necesitas. Te regresamos la lista trabajada.», el campo «Código de acceso» con
«Entrar» y «¿No tienes código? Pídeselo a quien te invitó.»
Derecha: una lista de ejemplo ya trabajada (cinco filas que se marcan una tras
otra al cargar) y el pie «Así regresa una agenda de 8 citas cuando la doctora no
puede ir.» Es la única animación que ocurre sin que el usuario haga nada.
Código inválido: el mensaje del servidor debajo del campo.

### Nueva
1. «¿Qué necesitas que hagamos con tu lista?» y el campo grande del pedido, con
   renglones de libreta. Debajo, «Ideas:» y tres ejemplos como enlaces que
   llenan el campo.
2. «Tu lista»: zona para soltar con «Sube una foto de tu agenda, un Excel o un
   CSV», «Arrástrala aquí o pégala con Ctrl + V.», el botón «Elegir archivo» y
   el enlace «Probar con una agenda de ejemplo» (carga `assets/agenda-ejemplo.jpg`
   como si el usuario la hubiera elegido). Con archivo: miniatura, nombre y
   «Quitar».
3. «Llamamos de parte de» (el `business_name` de hoy), un campo de una línea que
   se recuerda.
4. «Leer lista» y al lado «Primero te enseñamos lo que leímos. No llamamos a
   nadie hasta que tú lo digas.» Deshabilitado hasta tener pedido, lista y
   nombre.
Si la lectura falló (`read_failed`), el error del servidor va arriba del campo.

### Revisar (incluye «Leyendo»)
- Título «Revisa antes de llamar». Mientras lee: «Leyendo tu lista…», la foto con
  una franja amarilla que la recorre de arriba abajo en bucle lento y la lista
  vacía. Al terminar, las filas aparecen y el subtítulo dice cuántas leyó y a
  cuántas les falta algo (texto de la maqueta).
- «Entendimos:» + `goal_summary` en una caja suave; «Cambiar» lo vuelve editable
  ahí mismo. Las dudas de la lectura (`read_notes`) van debajo, en `--ink-2`.
- Izquierda, la foto (solo si el archivo es una imagen elegida en esta sesión;
  si no, una fila con el nombre del archivo). Pegajosa en web; en panel,
  recortada a 240 px con «Ver foto completa».
- Derecha, la lista: palomita, nombre, «10:00, limpieza», teléfono. Los problemas
  de cada persona (`issues`) van debajo en rosa, con el campo para corregir.
  Las notas informativas, en `--ink-2`.
- No se marcan renglones sobre la foto: el lector no sabe dónde está cada
  renglón en una foto real. (La maqueta lo hace solo con su foto de ejemplo.)
- «Horarios que vamos a ofrecer», agrupados por día, con chips y «Agregar
  horario». Solo si el encargo usa horarios.
- «Ver lo que va a decir la llamada» despliega `agent_instructions`.
- Barra pegada abajo: «Volver», «Llamamos de 9:00 am a 8:00 pm. A cada persona le
  marcamos máximo dos veces.» (con los valores reales) y «Llamar a N personas».
  Al tocarlo, en el mismo lugar: «¿Llamamos a N personas ahora?» con «Sí,
  llamar» y «Todavía no».

### En vivo
- Título: el pedido del usuario tal como lo escribió. Debajo, una línea de
  estado: «Marcando a 6 personas.», luego «En llamada con 5 personas. 1 de 6
  listas.» Al lado, «Detener llamadas» (confirmación en línea: «Las llamadas en
  curso terminan y ya no marcamos a nadie más.» con «Detener» y «Seguir»).
- La lista de quienes se llaman. Cada fila: nombre (con su marcatextos según el
  estado), teléfono chico, la onda con «En cola», «Marcando» o «En llamada»
  y el cronómetro desde que contestó (`call_started_at`); debajo, la última línea
  de lo que pasó con esa persona (el texto del último evento con su
  `person_id`, con el nombre en negritas). Al cerrar, la onda se va y a la
  derecha queda el resultado: `new_slot_label` o `status_label`, y abajo la
  nota y la duración.
- A la derecha (o abajo), el tablero de horarios.
- Debajo: «No llamamos a … porque …» para las excluidas.
- Al terminar: «Terminamos.» + `summary_line`, y «Ver lista trabajada» en lugar
  de «Detener llamadas».

### Lista trabajada (resultado)
- Título «Lista trabajada», «Nueva ronda» y «Guardar lista» (el CSV del servidor;
  en Deska con `deska.files.save`). Al guardar: «Lista guardada».
- «Pediste: …» y `summary_line`.
- Tres grupos, en este orden, cada uno con su número: **Te tocan a ti** (rosa,
  con el motivo), **Listos** (verde o tachado; columnas Persona, Cita original
  tachada, Quedó) y **Sin respuesta** (gris, con la nota del servidor). Un
  grupo vacío dice «Nada pendiente.» o se oculta si es «Sin respuesta».
- Tocar una persona de «Listos» despliega el resumen de su llamada (`summary`),
  sus eventos y la duración.

## Movimiento

Solo cuatro: la lista de ejemplo del acceso, la franja de lectura, los barridos
de marcatextos y la vida del tablero y las ondas en «En vivo». Con
`prefers-reduced-motion` no se anima nada y todo aparece en su estado final.

## Prohibido

Pastillas de colores, tarjetas, sombras genéricas, degradados, emojis, flechas
en botones, puntos medios entre datos, etiquetas en mayúsculas, letra
monoespaciada, el morado de Dialmoose y cualquier botón sin destino real.
