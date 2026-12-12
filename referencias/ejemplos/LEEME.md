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
  error), con teléfonos de ejemplo. Para el video ya no se edita a mano: usa
  el paquete de abajo.
- **Paquete del video (un comando):** copia `familia.ejemplo.csv`
  (`Nombre,Teléfono,Papel`, números falsos) a `familia.local.csv`, pon los
  números reales de la familia y corre
  `node scripts/preparar-video.mjs referencias/ejemplos/familia.local.csv --hora 17:30 --desde "+1 …"`.
  Valida los teléfonos (se detiene si uno está mal), escribe
  `agenda-video.local.csv` (citas de hoy desde las 10:00 cada 30 minutos,
  más una sexta fila con un teléfono de 9 dígitos que la revisión marca en
  rosa) y su foto `agenda-video.local.png`, e imprime la línea
  `ALLOWED_DEMO_NUMBERS=…` para Railway, el pedido y un mensaje de WhatsApp
  por familiar con su papel. `--ensayo` hace una agenda de 2 filas (papeles
  `aparta` y `clave`). Todo lo `.local.*` está en `.gitignore`: no se sube.
  La lista del día de grabación está en `docs/81-ensayo.md`.
- **Solo la foto:** `node scripts/foto-agenda.mjs <agenda.csv> <salida.png>`
  hace la hoja de libreta de cualquier CSV con `Nombre,Teléfono,Hora,Motivo`
  (Playwright; la letra viene de Google Fonts y, sin red, usa una letra a
  mano de la Mac y lo avisa).
- **Los números son de ejemplo.** En modo seguro no se llaman; para probar
  llamadas reales se cambian por números de `TEST_PHONE_NUMBERS`.

Encargo de prueba:
> La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a
> 7. Citas de 30 minutos.

Bruno va a mandar además una foto real de una agenda escrita a mano; si
llega, va en esta carpeta como `agenda-real.jpg`.
