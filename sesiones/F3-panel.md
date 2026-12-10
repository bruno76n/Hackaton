# F3: Panel

> **Estado:** Pendiente.
> **Antes de empezar:** lee [forma de trabajo](../docs/70-forma-de-trabajo.md).
> Índice: [plan](PLAN.md).

## Depende de

- [F2](F2-llamadas.md) en verde (o, si F2 espera algo de Bruno, empezar
  con las pantallas y conectar después).
- Deska instalado en la Mac de Bruno para cargar la carpeta.

## Objetivo

El panel «Ronda» funcionando dentro del lienzo de Deska, de punta a punta:
código de acceso, nuevo encargo, leyendo, revisar, en vivo y resultado.

## Qué se construye

1. **Leer la documentación de paneles de Deska:** tutorial, `panel.json`,
   SDK, sandbox y tokens de tema. Anotar en la bitácora cualquier cosa que
   no coincida con nuestros documentos.
   Leer: [panel de Deska](../docs/30-panel-deska.md), `referencias/enlaces-oficiales.md`.
2. **Base del panel:** `panel.json` (con el host exacto del servidor),
   `index.html`, `css/app.css` con tokens de Deska, `js/texts.js`,
   `js/api.js`, `js/store.js`, `js/ui.js`, `js/app.js`.
   Leer: [panel de Deska](../docs/30-panel-deska.md) («Archivos de código»),
   [diseño y textos](../docs/31-diseno-y-textos.md).
3. **Pantallas:** acceso, nuevo (soltar, pegar o elegir archivo; ejemplos
   del encargo; encargos recientes), leyendo, revisar (tabla editable,
   horarios, diálogo de confirmación), en vivo (contadores, filas con
   pastillas, eventos, detener), resultado (resumen, guardar CSV con
   `deska.files.save`, nuevo).
   Leer: [panel de Deska](../docs/30-panel-deska.md) («Pantallas»), [flujo](../docs/03-flujo.md).
4. **Sondeo:** `js/poller.js` cada 2 s con cursor, pausa al ocultarse,
   reintentos sin red.
   Leer: [panel de Deska](../docs/30-panel-deska.md) («Sondeo»).
5. **Recuperación:** al recargar, vuelve al encargo abierto en su pantalla.
6. **Ajustes del servidor** que pida el panel (si falta un campo, se agrega
   en la API y se actualiza [API](../docs/12-api.md)).

## Criterios de terminado

| Criterio | Cómo se demuestra |
|---|---|
| Deska carga la carpeta sin errores | Bruno la carga en «Cargar una carpeta»; si Code no tiene acceso a Deska, deja los pasos y Bruno confirma |
| De la foto al resultado, en el panel, con 2 o 3 números de prueba | Corrida completa; capturas en `panel/screenshots/` borrador |
| Se ve bien en tema claro y oscuro | Capturas de los dos |
| Recargar el panel a mitad de una ronda regresa a «En vivo» | Prueba a mano |
| «Guardar lista» guarda un CSV que Excel abre con acentos bien | Archivo guardado |

Como Code no puede ver la pantalla de Deska, Bruno manda capturas al final
de la fase y se corrige lo que haga falta.
