# Entrega y video

> **Qué cubre:** qué tiene que mostrar el video del Deskathon, cómo se
> explica la instalación, el README del repositorio y el envío del panel a
> revisión.
> **Se construye en:** F4 (README, capturas, envío). El video lo graba
> Bruno.
> **Se conecta con:** [visión](00-vision.md) (puntaje),
> [panel de Deska](30-panel-deska.md), [MCP](40-mcp.md),
> [panel para agentes](41-panel-agentes.md).

## Lo que el video tiene que mostrar

1. **El problema, en 10 segundos:** «La doctora amaneció enferma y tiene 14
   pacientes hoy. Alguien tiene que llamarles a todos».
2. **Ronda en el lienzo de Deska:** que se vea que es un panel dentro de
   Deska (vale 7 puntos).
3. **La foto de la agenda** soltada en el panel y el encargo escrito en una
   frase.
4. **La revisión:** la lista leída de la foto, con los horarios para mover.
5. **«Llamar»:** suenan los teléfonos de verdad (personas que aceptaron
   participar, con sus números en `ALLOWED_DEMO_NUMBERS`). Que se oiga al
   menos una llamada completa, con alguien que pide otro horario y el
   agente lo resuelve.
6. **La lista llenándose en vivo** y el resultado final con «Guardar lista».
7. **Cómo instalarlo** (lo piden los organizadores): ver abajo.
8. Si se hicieron F5 y F6: un agente de Deska usando las acciones de Ronda
   (vale 3 puntos más).

## Guion (unos 3 minutos)

**Antes de grabar:**
- `scripts/probar-servidor.sh` en verde contra Railway, y una llamada de
  prueba hecha ese mismo día.
- La foto: `agenda-video.csv` con los números de `ALLOWED_DEMO_NUMBERS` y
  `node scripts/foto-agenda.mjs` (ver `referencias/ejemplos/LEEME.md`), o una
  foto real de libreta con esos números.
- Quien va a contestar sabe su papel: una persona confirma, otra pide la
  tarde y acepta el horario que le ofrecen, otra no contesta.
- Deska con el lienzo limpio, el panel «Ronda» abierto y el código ya
  escrito; «Ronda para agentes» instalado y una tarea de Claude Code con el
  MCP conectado. Notificaciones del sistema apagadas.

| Tiempo | En pantalla | Qué se dice |
|---|---|---|
| 0:00–0:15 | El lienzo de Deska con el panel «Ronda» | «La doctora amaneció enferma y tiene cinco pacientes hoy. Alguien tiene que llamarles a todos. Con Ronda, eso es un encargo.» |
| 0:15–0:35 | Se suelta la foto en el panel y se escribe «La doctora no viene hoy. Pásalos al jueves o viernes en la tarde.» | «Le doy la foto de su agenda y lo que necesito, en una frase.» |
| 0:35–0:55 | «Revisar»: la lista leída, los horarios del jueves y viernes | «Ronda leyó la foto: nombres, teléfonos y citas, y armó los horarios para mover. Reviso y apruebo; nadie recibe una llamada antes.» |
| 0:55–1:45 | «Llamar», confirmar; la lista en vivo. Se oye completa la llamada de quien pide la tarde | «Les llama a todos al mismo tiempo. Escuchen esta…» (se deja oír la llamada) |
| 1:45–2:05 | El resultado y «Guardar lista» | «En dos minutos: quién confirmó, a quién se movió y a qué hora, y quién no contestó.» |
| 2:05–2:40 | Una tarea de Claude Code junto a «Ronda para agentes»: el agente muestra la lista en el tablero, se aprueba ahí y el tablero se llena | «Y cualquier agente de Deska puede usar Ronda: lo pide, me muestra la lista en el lienzo, apruebo ahí y la sigue hasta el final.» |
| 2:40–3:00 | El README: «Cómo instalar el panel» | «Para instalarlo: carga la carpeta `panel/` en Crear un panel o búscalo en Descubrir. El código está en GitHub.» |

## Cómo se instala (para el video y el README)

**Mientras Deska revisa el panel:**
1. Descargar o clonar el repositorio.
2. En Deska: Marketplace › Tuyos › Mis paneles › Crear un panel › «Cargar
   una carpeta» y elegir la carpeta `panel/`.
3. Abrir el panel en el lienzo y escribir el código de acceso del demo.

**Cuando Deska lo apruebe:** buscar «Ronda» en Descubrir e instalarlo.

## README del repositorio (F4)

En español, corto:
- Qué es Ronda en una frase y la historia de la doctora.
- Captura del panel en Deska.
- Cómo instalar el panel (arriba).
- Cómo funciona por dentro, en 5 líneas (panel → servidor → Claude lee la
  lista → Retell llama → resultados en vivo) y el diagrama de
  [arquitectura](10-arquitectura.md).
- Cómo correr el servidor propio (variables y comandos de
  [despliegue](60-despliegue.md)).
- Límites del demo (modo seguro, códigos, topes).
- Hecho para el Deskathon 2026 por Bruno Ortiz.

## Envío del panel a revisión (F4)

1. Probar en tema claro y oscuro dentro de Deska.
2. De 1 a 5 capturas en `panel/screenshots/` (revisión con datos de ejemplo,
   en vivo y resultado).
3. `id`, `name`, `author` y `version` correctos en `panel.json`.
4. «Enviar…» en Carpetas cargadas, con una descripción corta de qué hace y
   por qué necesita red (su único host es el servidor de Ronda).
5. Deska no dice cuánto tarda la revisión: **se envía en cuanto F4 está en
   verde**, no al final.

Esto lo hace Bruno desde su Deska (Code prepara todo y deja los pasos en
el reporte de F4).

## Envío del panel para agentes (F6)

Igual que el anterior, con la carpeta `panel-agents/` (id `ronda-agentes`).
Diferencias: no tiene red; pide el permiso `agent` y necesita un Deska con
SDK 8 (escritorio 2.9.0 o posterior) por el `agent.summary`; **una persona
de Deska lo revisa siempre**, y lee el resumen y la descripción de cada
acción. En «Qué cambió» conviene decir que es el tablero de Ronda para
agentes, que no se conecta a nada y que solo guarda el tablero en el
almacenamiento del panel. Antes de enviarlo, cada acción se prueba con
«Probar una acción» con el panel abierto y cerrado (ver
[panel para agentes](41-panel-agentes.md)).
