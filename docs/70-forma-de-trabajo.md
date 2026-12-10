# Forma de trabajo

> **Qué cubre:** cómo trabaja Claude Code en este proyecto: modo autónomo
> ligero, qué significa «verde», qué se prueba, commits y bitácora.
> **Se construye en:** todas las fases.
> **Se conecta con:** [CLAUDE.md](../CLAUDE.md), [plan](../sesiones/PLAN.md),
> [principios](01-principios.md).

## Por qué es distinto a Dialmoose

Esto es un demo para un hackathon con entrega mañana en la noche. **No
hay auditorías de fase, ni revisiones largas, ni pruebas para todo.** Si la
idea gusta, se rehace dentro de Dialmoose con su proceso completo. Aquí la
calidad se cuida así: arquitectura limpia desde el principio, pruebas solo
donde un error sería grave, y demostrar cada fase funcionando de verdad.

## Modo autónomo

- No preguntes. Decide con la opción más simple que cumpla los
  [principios](01-principios.md), anótala en la bitácora («Decisiones por
  revisar»: qué opciones viste, cuál elegiste y por qué) y sigue.
- Lee el archivo de la fase y solo los documentos que enlaza.
- Antes de usar cualquier servicio externo, lee su documentación oficial.
  Nada inventado.
- Si un mismo error sigue después de 3 intentos, cambia de camino. Si lo
  que falta es algo de Bruno (llave, cuenta, número), sigue con lo que no
  dependa de eso y anótalo en «Falta de Bruno».
- Si algo de estos documentos choca con la realidad (la documentación de un
  servicio dice otra cosa, o ves una forma claramente mejor y igual de
  rápida), hazlo de la forma correcta, actualiza el documento afectado y
  anótalo.
- No toques nada fuera del repositorio.

## Qué es «verde» para cerrar una fase

1. `uv run ruff check .` y `uv run ruff format --check .` pasan.
2. `uv run pytest` pasa (las pruebas que existan), contra el Postgres local
   de la sesión.
3. El despliegue en Railway responde y `/health` da `ok`.
4. **El criterio de terminado de la fase se demostró** de verdad (con la
   API, con una llamada a un número de prueba o con el panel en Deska) y
   se anotó en la bitácora cómo se demostró.

## Qué lleva pruebas automáticas

Solo esto, porque aquí un error sería grave o difícil de ver a mano:

| Pieza | Por qué |
|---|---|
| Horarios apartados (Postgres real) | Dos personas en el mismo horario arruinan el demo |
| Transiciones de estados | Un resultado pisado o una persona llamada dos veces |
| Normalización de teléfonos | Llamar al número equivocado |
| Modo seguro, topes, horario y «no llamar» | Llamadas no deseadas o gasto sin control |
| Firma del webhook y secreto de funciones | Que cualquiera cambie resultados |
| Mapeo de motivos de fin | Estados finales correctos |
| Etiquetas de fechas en español | Que el agente diga bien los horarios |

Lo demás (lector, panel, Retell) se prueba a mano con el criterio de la
fase.

## Commits

- En `main` directo, chicos, uno por parte, mensaje en español («F2: apartar
  y confirmar horarios»).
- Push frecuente (`git push origin HEAD:main`): Railway despliega solo, y en
  la nube lo que no se sube se puede perder.
- Al cerrar cada fase, un commit «F0 listo», «F1 listo»… **Sin etiquetas:**
  el proxy de GitHub de la nube las rechaza. Las demás reglas de git están
  en [la nube](65-nube.md).

## Código

- Cada archivo empieza con un comentario: qué es y por qué existe.
- Comentarios en español que expliquen el porqué, no lo obvio.
- Funciones cortas. Sin código muerto ni duplicado. Sin dependencias que no
  se usen.
- Nombres de código, tablas y endpoints en inglés.

## Bitácora (`bitacora/BITACORA.md`)

Es la memoria del proyecto: si pierdes contexto, lee `ESTADO.md` y la
bitácora y sabrás dónde vas. Secciones:
- **Sesiones:** una línea por parte terminada (fecha, fase, qué se hizo,
  commit).
- **Decisiones por revisar:** lo que decidiste sin Bruno.
- **Falta de Bruno:** lo que solo él puede dar.
- **Llamadas reales hechas:** número de prueba, para qué y resultado.

## Al cerrar cada fase

1. Verde (arriba).
2. `ESTADO.md`: estado de la fase, siguiente fase, «Falta de Bruno» al día,
   «Último cierre» con 3 a 5 líneas.
3. Una línea en «Sesiones» de la bitácora.
4. Commit «Fn listo» y push.
5. Seguir con la siguiente fase, salvo que sea el final de F4: ahí te
   detienes y das el reporte (ver «Cuándo detenerse» en `CLAUDE.md`).
