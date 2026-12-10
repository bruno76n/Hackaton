# Lector

> **Qué cubre:** cómo se pasa de una foto, un Excel o un CSV y un encargo en
> texto libre a una lista revisable, con Claude.
> **Se construye en:** F1.
> **Se conecta con:** [flujo](03-flujo.md), [datos](11-datos.md),
> [horarios](22-horarios.md) (expandir rangos), [API](12-api.md).

## Qué entra

- `business_name`: quién llama.
- `request_text`: el encargo en palabras normales. Ejemplos:
  - «La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4
    a 7. Citas de 30 minutos.»
  - «Confírmales la cita de mañana.»
  - «Avísales que ya está listo su pedido, que pasen antes de las 8.»
- `file` (opcional): foto de una libreta o agenda (puede estar escrita a
  mano), Excel o CSV.
- `today` y `BUSINESS_TZ`: para entender «hoy», «mañana», «el jueves».

## Preparar el archivo (`reader/files.py`)

- **HEIC** (fotos de iPhone) → JPG con pillow-heif.
- **Imágenes:** corregir orientación EXIF y redimensionar a un máximo de
  2000 px por lado, JPG calidad 85. Revisa en la documentación de Anthropic
  el tamaño máximo de imagen que acepta.
- **Excel:** primera hoja con openpyxl, a texto tipo CSV (máximo 200 filas).
- **CSV:** detectar separador (coma o punto y coma) y codificación (UTF-8 o
  Latin-1).
- El archivo vive solo en memoria y en una carpeta temporal mientras se
  lee; después se borra. Solo se guarda `file_name`.

## La llamada a Claude (`reader/claude.py`)

- Modelo: `claude-sonnet-5-5` (variable `READER_MODEL`, por si hay que
  cambiarlo). Llave: `RONDA_ANTHROPIC_API_KEY`, que se le pasa al cliente de
  forma explícita (no se usa `ANTHROPIC_API_KEY`, para no chocar con la
  llave de Claude Code en la sesión de la nube). Revisa en la documentación oficial cómo mandar imagen y cómo
  pedir salida estructurada (uso de herramientas con esquema JSON). Usa el
  SDK oficial `anthropic`.
- Una sola llamada con: el texto del encargo, el contenido del archivo
  (imagen o texto), la fecha de hoy con día de la semana y la zona horaria.
- Se pide la salida con **salida estructurada** (JSON outputs: `messages.parse` con
  un modelo Pydantic, que se manda como `output_config.format`) y este esquema.
  *Corregido el 2026-12-10:* la documentación oficial dice que Claude Sonnet 5.5
  responde 400 si se fuerza una herramienta con `tool_choice`, y recomienda JSON
  outputs para respuestas con forma fija. Los campos vacíos van como `""`, no
  `null`, para no usar uniones en el esquema:

```json
{
  "kind": "confirm | reschedule | notify | other",
  "goal_summary": "Una frase para la persona: qué se va a lograr",
  "agent_instructions": "Instrucciones para el agente, en segunda persona, en español de México. Qué decir, qué ofrecer, qué no prometer.",
  "slot_minutes": 30,
  "free_ranges": [{"from": "2026-12-17T16:00:00-06:00", "to": "2026-12-17T19:00:00-06:00"}],
  "people": [
    {"name": "Ana López", "phone": "33 1234 5678", "original_at": "2026-12-11T10:00:00-06:00", "note": "limpieza"}
  ],
  "notes": ["No se leyó bien el teléfono de la fila 4"]
}
```

Instrucciones clave para el modelo (van en el prompt del lector, en
`reader/claude.py`, en un solo lugar):
- Copiar los teléfonos tal como se ven; no completar dígitos que no se
  ven. Si un dato no se lee, dejarlo vacío y anotarlo en `notes`.
- No inventar personas. Si la foto tiene filas tachadas, no incluirlas y
  anotarlo.
- Resolver fechas relativas con la fecha de hoy y la zona dada. Si la cita
  original no trae fecha pero el encargo habla de «hoy», usar hoy.
- `free_ranges` solo si el encargo da horarios para mover. Si dice «en la
  tarde» sin horas, usar 16:00 a 19:00 y anotarlo en `notes`.
- `agent_instructions` nunca incluye datos de una persona en particular; es
  para todas.

## Después de leer

1. Normalizar teléfonos con `core/phones.py`:
   - 10 dígitos → México, `+52` + los 10 dígitos.
   - Con `+52`, `52`, `044`, `045`, `01` al inicio → limpiar a `+52` + 10.
   - Con `+1` y 10 dígitos → Estados Unidos.
   - Cualquier otra cosa → inválido (`invalid_phone`).
   - Para mostrar: `33 1234 5678`.
2. Marcar `duplicate_phone` si dos filas tienen el mismo número (se llama a
   la primera; la segunda queda excluida hasta que la persona decida).
3. Expandir `free_ranges` a horarios de `slot_minutes` con `core/slots.py`
   (máximo `MAX_SLOTS_PER_TASK`). Las etiquetas en español también salen de
   ahí: «jueves 17, 5:00 pm».
4. Guardar personas y horarios, poner el encargo en `review`.
5. Si no salió ninguna persona: `read_failed` con un mensaje claro
   («No encontré nombres ni teléfonos en la foto. Prueba con otra foto o
   un Excel.»).

## Errores

- El modelo no responde o tarda más de 60 s: un reintento; si falla otra
  vez, `read_failed`.
- Archivo que no se puede abrir: `read_failed` con `file_unreadable`.
- Más de `MAX_PEOPLE_PER_TASK` personas: se toman las primeras y se anota
  en `read_notes`.

## Pruebas

- `core/phones.py`: tabla de casos (con y sin lada, con espacios, guiones,
  044, +1, inválidos).
- `core/slots.py`: expandir rangos, cortar en el máximo, etiquetas en
  español (incluye «hoy» y «mañana»).
- El lector completo se prueba a mano con los archivos de
  `referencias/ejemplos/` y una foto real que tome Bruno.
