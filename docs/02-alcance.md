# Alcance

> **Qué cubre:** qué entra al demo, qué entra solo si sobra tiempo y qué
> queda fuera.
> **Se construye en:** todas las fases.
> **Se conecta con:** [visión](00-vision.md), [plan](../sesiones/PLAN.md),
> [para después](90-para-despues.md).

## Entra (sin esto no hay entrega): fases F0 a F4

- **Lector:** recibe una foto (JPG, PNG, HEIC o WebP), un Excel (.xlsx) o un
  CSV, más el encargo escrito. Saca nombre, teléfono y cita de cada persona,
  el tipo de encargo, las instrucciones para el agente y los horarios
  libres. Ver [lector](20-lector.md).
- **Revisión:** la persona corrige la lista, quita personas, ajusta
  horarios y aprueba.
- **Llamadas:** una llamada por persona con Retell, varias al mismo tiempo,
  con buzón de voz y resultado de cada una. Ver
  [llamadas con Retell](21-llamadas-retell.md).
- **Horarios apartados:** apartar, confirmar y liberar sin encimar a nadie.
  Ver [horarios](22-horarios.md).
- **Panel de Deska:** nuevo encargo, revisar, en vivo y resultado, con
  botón para guardar la lista resuelta. Ver [panel de Deska](30-panel-deska.md).
- **Límites del demo:** modo seguro, códigos de acceso, topes y horario.
  Ver [seguridad y límites](50-seguridad-y-limites.md).
- **Envío del panel a revisión de Deska** con sus capturas.

## Entra solo si sobra tiempo y Bruno lo dice: fases F5 y F6

- **Servidor MCP propio** para que cualquier agente (Claude Code dentro de
  Deska, Claude, ChatGPT) cree y lance encargos. Ver [MCP](40-mcp.md).
- **Panel para agentes de Deska** con acciones, para los 3 puntos extra.
  Ver [panel para agentes](41-panel-agentes.md).

## Queda fuera

- WhatsApp, Google Calendar y cualquier calendario externo.
- Reintentos automáticos a quien no contestó.
- Llamadas entrantes (si alguien devuelve la llamada).
- Escuchar las grabaciones dentro del panel (se guarda la liga, no se
  reproduce).
- Página web pública fuera de Deska.
- Cuentas de usuario, cobro, panel de administración.
- Inglés: la interfaz y el agente van en español de México.
- Cualquier código o integración con Dialmoose.

## La regla contra el exceso

Una idea nueva no entra, por buena que sea. Se anota en
[para después](90-para-despues.md). Si falta un detalle técnico, se
resuelve con la opción más simple que cumpla los
[principios](01-principios.md), y se anota en la bitácora.
