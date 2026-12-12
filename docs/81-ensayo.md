# Ensayo y día de grabación

> **Qué cubre:** la lista en orden para grabar el video con la familia: qué
> dejar listo, el ensayo corto, la toma completa y qué hacer si algo falla.
> **Se conecta con:** [entrega y video](80-entrega-y-video.md) (guion),
> [seguridad y límites](50-seguridad-y-limites.md) (modo seguro y topes),
> `referencias/ejemplos/LEEME.md` (el comando que arma todo).

## Antes

1. Copia `referencias/ejemplos/familia.ejemplo.csv` a
   `familia.local.csv` y pon el nombre, el teléfono y el papel de cada
   familiar (`aparta`, `clave`, `cancela`, `no-contesta`, `viernes`).
2. Corre:
   `node scripts/preparar-video.mjs referencias/ejemplos/familia.local.csv --hora 17:30 --desde "+1 …"`
   (`--hora`: cuándo vas a pulsar «Llamar»; `--desde`: el número de Telnyx
   que llama, el que termina en 0564). Te deja la agenda, la foto, la línea
   para Railway, el pedido y los mensajes. Manda cada mensaje por WhatsApp.
3. Variables en Railway (las que lee `server/app/config.py`):
   - `ALLOWED_DEMO_NUMBERS`: la línea que imprimió el comando. Tu número
     sigue en `TEST_PHONE_NUMBERS`. `DEMO_SAFE_MODE=true`.
   - `MAX_CONCURRENT_CALLS`: 5 alcanza para 5 familiares; si son más,
     súbelo (el comando avisa). `MAX_CONCURRENT_CALLS_GLOBAL` (10) no se toca.
   - `ACCESS_CODES`: que traiga el código de jueces (`jueces:…`).
   - `CALLING_HOURS`: que la hora de la toma quede dentro (por omisión
     `08:00-21:00`, hora de Ciudad de México). Fuera de ese rango no deja
     llamar.
4. `bash scripts/probar-servidor.sh https://ronda-demo.up.railway.app <código>`
   en verde.
5. En Deska: «Ronda» y «Ronda para agentes» cargados en el lienzo, código ya
   escrito. No molestar activado en la Mac y en tu teléfono.

## Ensayo (2 números)

Para probar el caso clave sin molestar a todos: copia `familia.local.csv` a
`familia-ensayo.local.csv`, pon **tu** número en la fila `aparta` y deja al
familiar `clave`. Corre el comando con `--ensayo` (agenda de 2 filas:
`agenda-ensayo.local.csv` y su foto). Suelta la foto, escribe el pedido,
«Llamar». Tú pides el jueves a las 4 al primer timbre; el familiar 2 contesta
tarde, pide lo mismo y el agente le dice que ya no está y le ofrece otro. En
el tablero, la celda del jueves a las 4 pasa de apartada (amarillo) a tomada
(verde) y parpadea en rosa cuando el familiar 2 la pide.

## Toma completa

1. Suelta `agenda-video.local.png`, escribe el pedido que imprimió el
   comando, «Revisar». La sexta fila (teléfono de 9 dígitos) sale en rosa y no
   se le llama; eso también se ve en el video.
2. «Llamar». En pantalla:
   - Las filas en amarillo mientras están en llamada.
   - El tablero de horarios: apartados en amarillo, tomados en verde.
   - La línea de cada fila con lo que va pasando.
3. Tarda de 2 a 3 minutos: suenan los 5 a la vez; la llamada clave dura
   más porque contesta tarde. A quien no contesta **no se le vuelve a
   marcar** (solo se reintenta si Retell no tenía línea libre). Si su buzón
   contesta, la fila queda como buzón de voz; también sirve.
4. Si algo sale mal:
   - **Una llamada no entra** (su fila acaba en rosa, en «Te tocan a ti»): revisa
     que ese número esté en `ALLOWED_DEMO_NUMBERS` y que tenga señal; repite
     la toma con una ronda nueva.
   - **Al familiar 2 le dan el jueves a las 4** (contestó antes que el
     familiar 1): repite con el familiar 2 contestando más tarde, hasta 5 o
     6 timbres.

## Después

1. «Guardar lista» y «Agregar a mi calendario» en el resultado.
2. La ronda queda en «Tus rondas» como respaldo, por si hay que regrabar
   solo el final.

## Al final del hackathon

Regresa el número de Telnyx a la conexión `covered-livekit-…` de Dialmoose.
