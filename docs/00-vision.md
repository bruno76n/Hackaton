# Visión

> **Qué cubre:** qué es Ronda, para quién, por qué existe, cómo se califica
> en el hackathon y qué no es.
> **Se construye en:** todas las fases.
> **Se conecta con:** [alcance](02-alcance.md), [flujo](03-flujo.md),
> [entrega y video](80-entrega-y-video.md).

## En una frase

**Das tu lista y lo que necesitas. Te regresamos la lista trabajada.**

Ronda es un agente que hace llamadas por ti. Le das una lista de personas
(una foto de la libreta de citas, un Excel o un CSV) y un encargo escrito
en palabras normales. Ronda les llama a todos al mismo tiempo, platica con
cada uno, confirma, mueve citas, avisa o deja recado, y te entrega la misma
lista ya resuelta.

## La historia del demo

> La doctora amaneció enferma y tiene 14 pacientes hoy.

La recepcionista le toma foto a la agenda, la suelta en Ronda y escribe:
«La doctora no viene hoy. Pásalos al jueves o viernes en la tarde». Revisa
la lista que Ronda leyó, aprieta «Llamar» y en el lienzo de Deska la lista
se va llenando mientras suenan los teléfonos: «Ana: pasó al jueves 5:00 pm.
Luis: canceló. Marta: no contestó, se dejó recado».

Esa es la escena que tiene que salir perfecta en el video. Todo lo demás es
secundario.

## Para quién

- **Cualquier negocio con citas o clientes:** consultorios, talleres,
  salones, restaurantes. Gente que no sabe de tecnología: no escribe
  prompts, no configura agentes, solo da la lista y el encargo.
- **En el hackathon:** los jueces de Deska. El tema es «agentes para
  todos»: herramientas que resuelven un problema completo, no chatbots.
  Ejemplos del hackathon: «das un video y te regresa la edición», «pides una
  tienda y te la hace».

## Para qué sirve (ejemplos de encargos)

- Confirmar las citas de mañana.
- Reagendar a todos los de un día que se canceló.
- Avisar que ya está listo un pedido o un carro.
- Recordar un pago pendiente a clientes del propio negocio.

## Cómo se califica en el Deskathon (puntos extra)

Hasta 10 puntos extra por integrar el producto a Deska como «community
panel»:
- **7 puntos** si funciona como panel dentro de Deska → fase F3.
- **3 puntos más** si otros agentes pueden usar sus acciones → fases F5 y
  F6 (opcionales, solo si sobra tiempo).
- **0 puntos** por solo programar con Deska.
- Se muestra en el video y se explica cómo instalarlo → ver
  [entrega y video](80-entrega-y-video.md).

## Qué no es

- **No es un producto para lanzar.** Es un demo que funciona de verdad, con
  llamadas reales, pero sin cobro, sin cuentas de usuario, sin panel de
  administración.
- **No es Dialmoose.** Es un proyecto aparte, en un repositorio nuevo, que
  no usa código de Dialmoose. Si la idea gusta, después se rehace dentro de
  Dialmoose con su arquitectura completa (ver [para después](90-para-despues.md)).
- **No es un sistema de citas.** No tiene agenda propia: los horarios libres
  los da la persona en el encargo.

## Nombre

«Ronda» es el nombre de trabajo (hacer la ronda de llamadas). Si Bruno lo
cambia, vive en tres lugares: `server/app/config.py` (`PRODUCT_NAME`),
`panel/panel.json` (`name`) y `panel/js/texts.js`.

## Quién lo hace

Bruno Ortiz. Claude Code escribe el código siguiendo estos documentos.
