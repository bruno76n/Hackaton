# Ejemplos para el lector

> **Qué cubre:** archivos de prueba para la fase F1 y respaldo para el video.

- `agenda-ejemplo.csv`: 8 citas de hoy de un consultorio. Trae a propósito
  casos difíciles:
  - Formatos distintos de teléfono (espacios, paréntesis, guiones, 044,
    +52).
  - Pedro Sánchez: teléfono incompleto (9 dígitos) → `invalid_phone`.
  - Lucía Morales: mismo teléfono que Ana López → `duplicate_phone`.
  - Diego Castillo: sin teléfono → `invalid_phone`.
  - La columna «Hora» no trae fecha: con el encargo «La doctora no viene
    hoy…», las citas son de hoy.
- `agenda-ejemplo.png`: la misma agenda como imagen de una libreta, para
  probar la lectura de fotos.
- `agenda-video.csv`: versión limpia para el video (5 citas, sin casos con
  error), por si la foto falla. **Antes de usarla**, cambia los teléfonos
  `33 0000 000X` por los de `ALLOWED_DEMO_NUMBERS`; si no, el modo seguro no
  los deja llamar.
- **Foto para el video:** con los teléfonos ya cambiados en
  `agenda-video.csv`, `node scripts/foto-agenda.mjs
  referencias/ejemplos/agenda-video.csv agenda-video.png` hace la hoja de
  libreta con esos números (en la nube; necesita Playwright y red a Google
  Fonts). Es la foto que se suelta en el panel. No la subas al repositorio
  si trae números reales.
- **Los números son de ejemplo.** En modo seguro no se llaman; para probar
  llamadas reales se cambian por números de `TEST_PHONE_NUMBERS`.

Encargo de prueba:
> La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a
> 7. Citas de 30 minutos.

Bruno va a mandar además una foto real de una agenda escrita a mano; si
llega, va en esta carpeta como `agenda-real.jpg`.
