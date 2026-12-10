# F1: Lector

> **Estado:** Pendiente.
> **Antes de empezar:** lee [forma de trabajo](../docs/70-forma-de-trabajo.md).
> Índice: [plan](PLAN.md).

## Depende de

- [F0](F0-arranque.md) en verde.
- `RONDA_ANTHROPIC_API_KEY` en el entorno de la nube. Si no está, construir todo y probar con una
  implementación falsa del `Reader` que regrese la lista de
  `referencias/ejemplos/agenda-ejemplo.csv`; anotarlo.

## Objetivo

Crear un encargo con una foto, un Excel o un CSV y un texto, y obtener por
la API una lista revisable y editable, con horarios libres.

## Qué se construye

1. **`core/phones.py`** con sus pruebas.
   Leer: [lector](../docs/20-lector.md) («Después de leer»).
2. **`core/slots.py`:** expandir rangos, códigos `h1…`, etiquetas en
   español («hoy 10:00 am», «jueves 17, 5:00 pm») e interpretar
   preferencias simples. Con pruebas.
   Leer: [horarios](../docs/22-horarios.md) («Ofrecer»), [lector](../docs/20-lector.md).
3. **`core/states.py`** con las transiciones del encargo y de la persona, y
   **`core/messages.py`** con los textos. Pruebas de transiciones.
   Leer: [flujo](../docs/03-flujo.md), [diseño y textos](../docs/31-diseno-y-textos.md)
   («Textos del servidor»).
4. **`reader/files.py`:** HEIC, imágenes, Excel y CSV.
   Leer: [lector](../docs/20-lector.md) («Preparar el archivo»).
5. **`reader/claude.py`:** la llamada a Claude con salida estructurada.
   Revisar la documentación oficial de Anthropic (visión y uso de
   herramientas).
   Leer: [lector](../docs/20-lector.md) («La llamada a Claude»).
6. **Endpoints:** `POST /v1/tasks` (con tarea de fondo), `GET /v1/tasks`,
   `GET /v1/tasks/{id}`, `PATCH`, `PUT .../people`, `PUT .../slots`,
   `POST .../cancel`. Con eventos y `next_cursor`.
   Leer: [API](../docs/12-api.md), [datos](../docs/11-datos.md).

## Pruebas

- Teléfonos, horarios y etiquetas, transiciones (unitarias).
- Editar fuera de `review` → `invalid_state`.

## Criterios de terminado

| Criterio | Cómo se demuestra |
|---|---|
| La foto de ejemplo y el CSV de ejemplo dan una lista correcta | `curl` a `POST /v1/tasks` y `GET` hasta `review`; pegar el resultado en la bitácora |
| El encargo «La doctora no viene hoy, pásalos al jueves o viernes de 4 a 7» da `kind = reschedule` y horarios de 30 min | Mismo `GET` |
| Un teléfono incompleto sale con `invalid_phone` y uno repetido con `duplicate_phone` | CSV de ejemplo con esos casos |
| Editar personas y horarios funciona en `review` | `PUT` y `GET` |
| ruff y pytest en verde | Salida de los comandos |

Si Bruno ya mandó la foto real de una agenda, probarla también y anotar
qué tan bien la leyó.
