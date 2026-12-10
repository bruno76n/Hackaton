# F4: Pulido del demo

> **Estado:** Pendiente.
> **Antes de empezar:** lee [forma de trabajo](../docs/70-forma-de-trabajo.md).
> Índice: [plan](PLAN.md).

## Depende de

[F3](F3-panel.md) en verde.

## Objetivo

Que el demo se pueda grabar sin sorpresas y que el panel quede listo para
enviarse a revisión de Deska.

## Qué se construye

1. **Ensayo general:** un encargo con 4 a 6 números de prueba y casos
   distintos (confirma, pide otro día, cancela, no contesta, contesta otra
   persona). Corregir lo que salga raro: textos del agente, tiempos,
   etiquetas, estados. Ajustes al prompt en `voice/prompt.md` y anotados.
   Leer: [prompt del agente](../docs/23-prompt-agente.md), [entrega y video](../docs/80-entrega-y-video.md).
2. **Errores bonitos:** sin conexión, archivo ilegible, fuera de horario,
   tope alcanzado, código inválido. Todos con mensaje en español y una
   salida clara en el panel.
   Leer: [API](../docs/12-api.md) (errores), [diseño y textos](../docs/31-diseno-y-textos.md).
3. **Limpieza de datos:** el barrido borra encargos de más de 7 días.
   Leer: [seguridad y límites](../docs/50-seguridad-y-limites.md).
4. **Datos de ejemplo para el video:** `referencias/ejemplos/` ya trae la
   agenda del «Consultorio de la Dra. Ana Ruiz» en CSV y en imagen. Dejar
   una versión «limpia» (sin los casos con error, con los números de
   `ALLOWED_DEMO_NUMBERS`) lista para el video, por si la foto real falla.
5. **README** del repositorio.
   Leer: [entrega y video](../docs/80-entrega-y-video.md) («README»).
6. **Capturas y `panel.json` final** para el envío a revisión.
   Leer: [entrega y video](../docs/80-entrega-y-video.md) («Envío del panel a revisión»).

## Criterios de terminado

| Criterio | Cómo se demuestra |
|---|---|
| Ensayo general sin errores con 4 a 6 números | `GET` final y eventos en la bitácora |
| Cada error se ve con su mensaje en el panel | Capturas o descripción en la bitácora |
| README completo | Archivo |
| `panel/screenshots/` con 3 a 5 capturas y `panel.json` final | Archivos |
| ruff y pytest en verde | Salida de los comandos |

## Al terminar: detenerse y reportar

Reporte corto para Bruno:
- Qué quedó funcionando y cómo probarlo.
- Pasos exactos para enviar el panel a revisión desde su Deska.
- Lo que sigue en «Falta de Bruno».
- Decisiones por revisar más importantes.
- Si cree que da tiempo para F5 y F6, y cuánto calcula.

No empezar F5 sin que Bruno lo diga.
