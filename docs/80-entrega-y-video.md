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
