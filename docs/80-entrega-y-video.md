# Entrega y video

> **Qué cubre:** el guion del video de 2 minutos, lo que tiene que mostrar,
> cómo se explica la instalación, el README y los textos de entrega, y el
> envío de los paneles a revisión.
> **Se construye en:** cierre. El video lo graba Bruno.
> **Se conecta con:** [visión](00-vision.md) (puntaje),
> [panel de Deska](30-panel-deska.md), [MCP](40-mcp.md),
> [panel para agentes](41-panel-agentes.md), [ensayo](81-ensayo.md).

## Guion (2 minutos)

| Tiempo | En pantalla | Lo que dice Bruno |
|---|---|---|
| 0:00–0:10 | Deska con el panel Ronda | El problema: la doctora amaneció enferma, seis pacientes, alguien tiene que llamarles. «Con Ronda, eso es un encargo.» |
| 0:10–0:20 | Suelta la foto y escribe el pedido | «Le doy la foto de la agenda y lo que necesito, en una frase.» |
| 0:20–0:32 | Revisar: la lista, el teléfono malo en rosa; aprobar | «Un agente leyó la foto y armó el plan. A uno le falta un dígito y no le va a llamar. Nadie recibe una llamada hasta que yo apruebo.» |
| 0:32–0:42 | Diagrama «cómo funciona por dentro» | «Ahora cinco agentes llaman al mismo tiempo y se reparten los horarios: cuando uno aparta, los demás ya no lo ofrecen.» |
| 0:42–1:15 | En vivo: se oye la llamada del familiar que pide un horario ya apartado | Silencio; se oye la llamada. «Nunca da la misma cita dos veces.» |
| 1:15–1:30 | Lista trabajada, Guardar lista, Agregar a mi calendario | «Me regresa la lista trabajada y las citas nuevas directo a mi calendario.» |
| 1:30–1:45 | Un agente usando Ronda en Deska | «Y cualquier agente de Deska puede usar Ronda.» |
| 1:45–2:00 | Cómo instalarlo | «Crear un panel, Cargar una carpeta, y listo. También es página web.» |

El diagrama de 0:32 es el Mermaid de «Cómo funciona por dentro» del
[README](../README.md).

**Antes de grabar:**
- La agenda del video sale de un solo comando:
  `node scripts/preparar-video.mjs referencias/ejemplos/familia.local.csv`
  (`familia.local.csv` es una copia de `familia.ejemplo.csv` con los números
  reales, que no se sube). Genera `agenda-video.local.csv` y su foto
  `.png`, la línea `ALLOWED_DEMO_NUMBERS` para Railway y los mensajes de
  WhatsApp con el papel de cada quien. Ya no se edita `agenda-video.csv` ni
  se corre `foto-agenda.mjs` a mano.
- La lista completa del día de grabación (servidor, Deska, quién contesta
  qué, ensayo) está en [ensayo](81-ensayo.md).

## Lo que el video tiene que mostrar

1. **Qué es y para quién**, en los primeros 10 segundos: la doctora, sus
   pacientes, alguien tiene que llamarles.
2. **Ronda dentro de Deska:** que se vea que es un panel en el lienzo
   (vale 7 puntos).
3. **La foto y el pedido en una frase**: entrada de consumidor, no un chat.
4. **El agente lector decidiendo:** la lista leída, el plan y lo que no
   cuadra marcado (el teléfono incompleto). La aprobación antes de llamar.
5. **Cómo funciona por dentro:** varios agentes de voz a la vez,
   coordinados por los horarios compartidos.
6. **La llamada clave completa:** alguien pide un horario que otro agente
   ya apartó y el agente ofrece otro sin dudar. Tiene que salir perfecta.
7. **El resultado terminado:** la lista trabajada, «Guardar lista» y
   «Agregar a mi calendario».
8. **Otro agente usando Ronda** desde Deska (vale 3 puntos más).
9. **Cómo instalarlo** (lo piden los organizadores): ver abajo.

## Cómo se instala (para el video y el README)

**Mientras Deska revisa el panel:**
1. Descargar o clonar el repositorio.
2. En Deska: Marketplace › Tuyos › Mis paneles › Crear un panel › «Cargar
   una carpeta» y elegir la carpeta `panel/`.
3. Abrir el panel en el lienzo y escribir el código de acceso del demo.

**Cuando Deska lo apruebe:** buscar «Ronda» en Descubrir e instalarlo.

## README y textos de entrega

- El [README](../README.md) es para un juez con prisa: qué es, para quién,
  cómo probarlo, cómo instalarlo en Deska, cómo usarlo desde un agente, cómo
  funciona por dentro (diagrama Mermaid), capturas, servidor propio y
  límites del demo.
- Los textos para el formulario del hackathon y para la revisión de los
  paneles en Deska están en [ENTREGA.md](../ENTREGA.md). El enlace del video
  y el código para jueces se pegan a mano; el código se crea en
  `ACCESS_CODES` y no se sube al repositorio.

## Envío del panel a revisión (F4)

1. Probar en tema claro y oscuro dentro de Deska.
2. De 1 a 5 capturas en `panel/screenshots/` (revisión con datos de ejemplo,
   en vivo y resultado).
3. `id`, `name`, `author` y `version` correctos en `panel.json`.
4. «Enviar…» en Carpetas cargadas, con los textos de «Revisión de Deska: `panel/`» de
   [ENTREGA.md](../ENTREGA.md).
5. Deska no dice cuánto tarda la revisión: **se envía en cuanto F4 está en
   verde**, no al final.

Esto lo hace Bruno desde su Deska (Code prepara todo y deja los pasos en
el reporte de F4).

## Envío del panel para agentes (F6)

Igual que el anterior, con la carpeta `panel-agents/` (id `ronda-agentes`).
Diferencias: no tiene red; pide el permiso `agent` y necesita un Deska con
SDK 8 (escritorio 2.9.0 o posterior) por el `agent.summary`; **una persona
de Deska lo revisa siempre**, y lee el resumen y la descripción de cada
acción. Los textos («Qué cambió», red, qué guarda y
cada acción) están en «Revisión de Deska: `panel-agents/`» de
[ENTREGA.md](../ENTREGA.md). Antes de enviarlo, cada acción se prueba con
«Probar una acción» con el panel abierto y cerrado (ver
[panel para agentes](41-panel-agentes.md)).
