# Panel de Deska

> **Qué cubre:** el panel «Ronda» que vive en el lienzo infinito de Deska:
> su `panel.json`, las reglas del sandbox que lo limitan, sus pantallas,
> cómo sondea al servidor, cómo recibe y guarda archivos y cómo se carga.
> **Se construye en:** F3 (y F4 para capturas y envío a revisión).
> **Se conecta con:** [API](12-api.md), [diseño y textos](31-diseno-y-textos.md),
> [flujo](03-flujo.md), [entrega y video](80-entrega-y-video.md).

Antes de escribir una línea, lee en la documentación oficial de Deska:
«Crea tu primer panel», la referencia de `panel.json`, la del SDK, el
sandbox y los tokens de tema (enlaces en `referencias/enlaces-oficiales.md`).
Lo de abajo es el resumen de lo que importa; si algo no coincide, gana la
documentación.

## Qué es un panel

Una carpeta de archivos web con `panel.json` en la raíz. No se compila ni
se aloja: Deska la corre en un sandbox y el panel habla con la app solo por
`window.deska` (se carga con `<script src="/__deska/sdk.js"></script>`
antes del código propio). Requiere Deska 1.26.0 o posterior.

## `panel/panel.json` (punto de partida)

```json
{
  "schema": 1,
  "id": "ronda",
  "name": "Ronda",
  "version": "0.1.0",
  "description": "Das tu lista y lo que necesitas. Un agente de voz les llama a todos y te regresa la lista resuelta.",
  "author": "Bruno Ortiz",
  "icon": "icon.svg",
  "color": "#7c3aed",
  "category": "productivity",
  "permissions": ["notify"],
  "network": ["ronda-demo.up.railway.app"],
  "sdk": 1,
  "contributes": {
    "panel": { "entry": "index.html", "scope": "workspace", "size": { "width": 780, "height": 640 } }
  }
}
```

- `id`: el primer envío lo reserva para la cuenta. Si `ronda` está tomado,
  usar `ronda-llamadas` y anotarlo.
- `category`: `productivity` (la referencia acepta productivity, media, dev,
  ambient u other).
- `network`: el host exacto, sin `https://` ni rutas si así lo pide la
  referencia. Los subdominios no cuentan; solo HTTPS.
- `sdk`: `1`. Según la referencia, `storage`, `files`, `on`, `setTitle` y
  `notify` existen desde la versión 1; 2 a 8 solo agregan embeds, Extras,
  cuentas, agentes, archivos abiertos y sync, que este panel no usa
  (corregido el 2026-12-10; antes decía 7).
- El host del servidor vive en dos lugares que deben coincidir: `network`
  de `panel.json` y `SERVER_URL` en `panel/js/config.js`.
- Este panel **no** declara `agent`. Un panel con acciones para agentes no
  puede usar red; eso es otro panel (ver [panel para agentes](41-panel-agentes.md)).

## Reglas del sandbox que cambian cómo se programa

| Regla | Qué hacemos |
|---|---|
| Solo `fetch` a hosts declarados, HTTPS; el origen llega como `null` | El servidor responde `Access-Control-Allow-Origin: *` (ver [API](12-api.md)) |
| Sin `localStorage`, `sessionStorage` ni cookies | El código de acceso y el último encargo abierto van en `deska.storage` |
| Scripts y estilos solo del paquete; sin CDN, sin `eval` | Todo el JS y CSS vive en la carpeta. Sin librerías externas |
| Google Fonts no carga | Usar la tipografía que den los tokens de Deska, o empaquetar Inter en woff2 |
| `alert`, `confirm`, `prompt`, `window.open` no hacen nada | Diálogos propios dentro de la página; enlaces con `deska.openUrl` (requiere permiso `open-url`, solo si hace falta) |
| Los formularios no navegan | Manejar `submit` con JS y `fetch` |
| Archivos: solo los que la persona elige, pega o arrastra | `<input type="file">`, evento `drop` (con `preventDefault` en `dragover`) y `paste` |
| Descargas bloqueadas | Guardar con `deska.files.save(blob, nombre)`, que abre el diálogo del sistema y necesita el foco |
| Sin micrófono ni cámara | El encargo se escribe |
| Los paneles ocultos siguen corriendo | Pausar el sondeo con `deska.on('visibility', …)` cuando `visible` es falso |
| El panel puede recargarse en cualquier momento | Al iniciar (`deska.ready()`), leer de `deska.storage` el código y el encargo abierto, y volver a esa pantalla |
| Sin llaves secretas en el panel | El panel solo guarda el código de acceso del demo; las llaves viven en el servidor |

## Archivos de código

```
panel/
├── panel.json  index.html  icon.svg
├── css/app.css            # usa var(--deska-*) para claro y oscuro
├── js/config.js           # dirección del servidor (la misma que network)
├── js/texts.js            # todos los textos (ver diseño y textos)
├── js/api.js              # fetch con X-Access-Code, tiempo máximo 15 s, errores en español
├── js/store.js            # deska.storage: código, encargo abierto
├── js/poller.js           # sondeo cada 2 s con cursor, pausa si está oculto
├── js/ui.js               # helpers mínimos para crear elementos y diálogos
├── js/views/access.js  js/views/new.js  js/views/reading.js
├── js/views/review.js  js/views/live.js  js/views/result.js
├── js/app.js              # arranque y cambio de pantalla según el estado del encargo
└── screenshots/           # 1 a 5 capturas (F4)
```

Sin frameworks ni compilación. Módulos ES (`<script type="module">`) si el
sandbox los acepta; si no, scripts normales en orden.

## Pantallas

La pantalla sale del estado del encargo abierto, no de botones sueltos:
sin encargo → Nuevo; `reading` → Leyendo; `review` → Revisar; `calling` →
En vivo; `done` o `cancelled` → Resultado; `read_failed` → Nuevo con el
error arriba.

1. **Acceso** (solo la primera vez): campo «Código de acceso». Valida con
   `GET /v1/me` y lo guarda en `deska.storage`.
2. **Nuevo encargo:** «¿Quién llama?», zona para soltar la foto, el Excel o
   el CSV (también pegar o elegir), «¿Qué necesitas?» con tres ejemplos
   que llenan el texto al tocarlos, y el botón «Preparar». Abajo,
   «Encargos recientes» (`GET /v1/tasks`).
3. **Leyendo:** «Leyendo tu lista…» con la vista previa de la foto. Sondea
   hasta que cambie el estado.
4. **Revisar:**
   - Arriba, el encargo en una frase (`goal_summary`, editable) y las dudas
     del lector (`read_notes`) en un aviso.
   - La lista como tabla editable: incluir (casilla), nombre, teléfono,
     cita. Las filas con problema se marcan con su texto («Teléfono
     incompleto»).
   - Horarios libres como fichas, con «Quitar» y «Agregar horario».
   - «Ver instrucciones para el agente» (desplegable, editable).
   - Botón principal «Llamar a N personas» → diálogo: «Se van a hacer N
     llamadas reales. ¿Seguimos?» con «Sí, llamar» y «Todavía no».
   - Cada cambio se guarda con `PUT/PATCH` al salir del campo.
5. **En vivo:**
   - Contadores arriba: en curso, listas, sin contestar.
   - La lista con una pastilla de estado por fila y, al lado, lo que se
     acordó («Jueves 17, 5:00 pm», «Canceló», «Recado en buzón»). Las filas
     en llamada llevan una animación sutil de onda.
   - La línea de eventos, lo más nuevo arriba.
   - «Detener las que faltan» (cancelar).
6. **Resultado:** la frase de resumen, la lista final, «Guardar lista»
   (pide `result.csv` y lo guarda con `deska.files.save`), «Nuevo encargo».
   Al terminar, si el panel tiene permiso, `deska.notify` con el resumen.

## Sondeo

- `GET /v1/tasks/{id}?after_event=<cursor>` cada 2 s en `reading` y
  `calling`. En los demás estados no se sondea.
- Pausa cuando el panel está oculto; al volver, un sondeo inmediato.
- Si falla la red: reintento con espera creciente hasta 10 s y un aviso
  discreto «Sin conexión, reintentando».
- El panel nunca calcula estados: pinta lo que llega.

## Probar y cargar

- Mientras se programa: la herramienta de vista previa del repositorio de
  ejemplos de Deska (`npm run preview -- ruta/a/panel`), solo como apoyo.
- **Siempre probar dentro de Deska:** Marketplace › Tuyos › Mis paneles ›
  Crear un panel › «Cargar una carpeta» y elegir `panel/`. Deska la valida,
  la agrega al escritorio y la recarga al guardar. Revisar en tema claro y
  oscuro.
- Como Code trabaja en la nube y Deska corre en la Mac de Bruno, esto lo
  hace Bruno: baja `panel/` del repositorio (`git pull` o «Download ZIP»),
  lo carga y le manda capturas a Code. Code sube el panel con cada cambio y
  avisa qué revisar.
- El envío a revisión es parte de F4 (ver [entrega y video](80-entrega-y-video.md)).
