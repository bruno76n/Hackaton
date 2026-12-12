# Ronda: guía para Claude Code

Ronda es el demo de un hackathon (Deskathon, de Deska). Le das una lista de
personas y un encargo ("la doctora no viene hoy, pásalos al jueves") y un
agente de voz les llama a todos al mismo tiempo, resuelve cada caso y te
regresa la lista trabajada. Vive como panel en el lienzo de Deska.

**Es un demo, no un producto para lanzar.** Se entrega mañana en la noche
(viernes 11 de diciembre de 2026). Lo importante es que funcione de verdad
de punta a punta y se vea bien en el video. Nada de arquitectura gigante ni
revisiones largas.

## Antes de cualquier tarea

0. **¿Nube o local?** En la nube (claude.ai/code), al empezar cada sesión
   corre `bash scripts/cloud-start.sh` (prepara git, Postgres de pruebas y
   dependencias; es idempotente); las reglas están en `docs/65-nube.md`. En
   la Mac de Bruno, sigue `docs/66-local.md` (Postgres, variables, simulador
   y cómo cargar los paneles). Léelo en la primera sesión de cada lugar.
1. Lee `ESTADO.md`: dice en qué fase vas y qué falta.
2. Abre `sesiones/PLAN.md` y el archivo de la fase en curso. Ahí dice qué
   construir y qué documentos leer para cada parte.
3. Lee solo esos documentos. El índice de todos está en `docs/README.md`.
   Cada dato vive en un solo documento; los demás lo enlazan.

## Reglas que no se rompen

1. **Llamadas reales solo a números de prueba.** Durante la construcción,
   nunca llames a un número que no esté en la variable `TEST_PHONE_NUMBERS`.
   El servidor lo hace cumplir también en código mientras
   `DEMO_SAFE_MODE=true`. Ver `docs/50-seguridad-y-limites.md`.
2. **No inventes APIs.** Antes de usar Retell, Telnyx, el SDK de paneles de
   Deska, la API de Anthropic o el SDK de MCP, lee su documentación oficial
   (enlaces en `referencias/enlaces-oficiales.md`). Si un campo no existe en
   la documentación, no lo uses.
3. **El proveedor de voz va detrás de un adaptador.** Nada fuera de
   `server/app/voice/` sabe que existe Retell. El día de mañana se cambia por
   Dialmoose sin tocar lo demás. Ver `docs/10-arquitectura.md`.
4. **El servidor es la única fuente de verdad.** El panel solo muestra y
   manda acciones; no decide estados ni horarios.
5. **Código limpio y explicado.** Nombres de código y API en inglés;
   comentarios y textos de la interfaz en español. Cada archivo empieza con un
   comentario de qué es y por qué existe. Sin código muerto ni duplicado.
6. **No toques nada fuera del repositorio:** ni cuentas, ni configuración de
   la Mac, ni otros proyectos.

## Cómo se trabaja

Modo autónomo y rápido. El detalle está en `docs/70-forma-de-trabajo.md`.
En corto:
- No preguntes: decide con la opción más simple que cumpla, anótala en
  `bitacora/BITACORA.md` («Decisiones por revisar») y sigue.
- Pruebas automáticas solo donde se puede romper algo de verdad (horarios
  apartados, estados, teléfonos, firmas, límites). Lo demás se demuestra con
  el criterio de terminado de la fase.
- Commits chicos, mensaje en español, y `git push origin HEAD:main` seguido
  (si la máquina de la sesión se recicla, lo no subido se pierde). **Sin
  etiquetas ni `gh pr`**: el proxy de GitHub de la nube los rechaza. Al
  cerrar una fase, actualiza `ESTADO.md` y deja una línea en la bitácora.
- Si un mismo error sigue tras 3 intentos, prueba otro camino. Si lo que
  falta es una llave o una cuenta, sigue con lo que no depende de ella y
  anótalo en «Falta de Bruno».

## Cuándo detenerse

- Al terminar la fase F4 (el núcleo del demo listo): das el reporte y
  esperas. Las fases F5 y F6 solo se hacen si Bruno lo dice.
- Si falta algo que solo Bruno puede dar y ya no hay nada más que avanzar.
- Si Bruno lo pide.

## Comandos

Están en `docs/60-despliegue.md` (servidor local, pruebas, despliegue,
configurar Retell y cargar el panel en Deska).
