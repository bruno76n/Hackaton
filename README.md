# Ronda

**Das tu lista y lo que necesitas. Te regresamos la lista trabajada.**

![Ronda en vivo: cada llamada y el tablero de horarios](docs/img/ronda-web.png)

Ronda hace por ti la ronda de llamadas. Le das la foto de tu agenda (o un
Excel o CSV) y escribes en una frase lo que necesitas. Unos agentes de voz
les llaman a todos al mismo tiempo, resuelven cada caso y te regresan la
misma lista ya resuelta, con las citas nuevas listas para tu calendario. No
es un chat: es un encargo que se entrega terminado.

## Para quién

Consultorios, salones, talleres, escuelas: cualquiera con una agenda y gente
a quien llamar. Nadie escribe prompts ni configura agentes.

> La doctora amaneció enferma y tiene seis pacientes hoy. La recepcionista le
> toma foto a la agenda y escribe «Pásalos al jueves o viernes en la tarde».
> Revisa, aprueba, y en dos minutos tiene quién confirmó, a quién se movió y
> a qué hora, y quién no contestó.

## Pruébalo

- **App web:** <https://ronda-demo.up.railway.app>
- **Código de acceso:** viene en la descripción de la entrega.
- Toca «Probar con una agenda de ejemplo» o sube tu propia foto, Excel o CSV.

En modo demo Ronda lee cualquier lista y arma el plan completo, pero **solo
llama a números autorizados**: las demás personas aparecen en la revisión
con el aviso «En el demo solo llamamos a números autorizados».

## Instalar en Deska

1. Descarga o clona este repositorio.
2. En Deska: **Marketplace › Tuyos › Mis paneles › Crear un panel › «Cargar
   una carpeta»** y elige la carpeta `panel/`.
3. Abre el panel «Ronda» en el lienzo y escribe el código de acceso.

Para el tablero de agentes, repite los pasos con la carpeta `panel-agents/`
(«Ronda para agentes»; necesita Deska de escritorio 2.9.0 o posterior).

Cuando Deska los apruebe: busca «Ronda» en **Descubrir** e instálalo.

## Usarlo desde un agente

Ronda también es un servidor MCP. Conéctalo a Claude Code (en la terminal o
en una tarea de Deska):

```bash
claude mcp add --transport http ronda https://ronda-demo.up.railway.app/mcp \
  --header "X-Access-Code: <tu código>"
```

Y pídele, por ejemplo: «Aquí está la agenda de hoy del consultorio. La
doctora no viene: muéstrame la lista en Ronda para agentes y, cuando apruebe,
pásalos al jueves en la tarde». El agente crea la ronda, te la muestra en el
lienzo, espera a que apruebes ahí y la va llenando hasta el resumen. Las
instrucciones para el agente están en
[panel-agents/COMO-USAR.md](panel-agents/COMO-USAR.md); las herramientas, en
[docs/40-mcp.md](docs/40-mcp.md).

## Úsalo desde Claude en la web

Los conectores de Claude en la web no mandan encabezados, así que el código va
dentro de la dirección:

1. En Claude, entra a **Personalizar › Conectores › Agregar › Personalizado › Web**.
2. Ponle de nombre «Ronda» y pega la dirección con tu código:
   `https://ronda-demo.up.railway.app/mcp/<tu código>`
3. En un chat nuevo, con el conector activo, pídele por ejemplo: «Aquí está la
   agenda de hoy del consultorio de la Dra. Ruiz. La doctora no viene:
   muéstrame la lista en Ronda y, cuando te diga que sí, pásalos al jueves en
   la tarde».

Claude arma la ronda, te enseña la lista, llama solo cuando le dices que sí y
te va contando cómo va hasta el resumen. La dirección lleva tu código: no la
compartas.

## Cómo funciona por dentro

```mermaid
flowchart LR
    A["Foto, Excel o CSV<br/>+ el pedido en una frase"] --> B["Agente lector<br/>(Claude)"]
    B --> C["Plan que revisas<br/>y apruebas"]
    C --> D1["Agente de voz 1"]
    C --> D2["Agente de voz 2"]
    C --> D3["Agente de voz N"]
    D1 <--> H[("Horarios compartidos<br/>(Postgres)")]
    D2 <--> H
    D3 <--> H
    D1 --> R["Lista trabajada<br/>y calendario (.ics)"]
    D2 --> R
    D3 --> R
```

- **El agente lector** (Claude) lee la foto o el archivo y el pedido, y
  decide el plan: a quién llamar, qué horarios ofrecer y qué decirle a cada
  quien. Marca lo que no cuadra: teléfonos incompletos, repetidos o sin
  teléfono.
- **Tú apruebas.** Nadie recibe una llamada antes.
- **Un agente de voz por persona** (Retell), todos al mismo tiempo. A mitad
  de la llamada usa sus herramientas: consultar horarios libres, apartar uno,
  confirmarlo y registrar el resultado.
- **Se coordinan por los horarios compartidos:** apartar es atómico en
  Postgres, así que si dos personas piden el mismo horario a la vez, solo uno
  lo gana y el otro agente ofrece otro al instante. Un apartado que no se
  confirma se libera solo a los dos minutos.
- **Lo ves en vivo:** cada llamada y el tablero de horarios. Al final, la
  lista trabajada (Te tocan a ti, Listos, Sin respuesta), «Guardar lista»
  (CSV) y «Agregar a mi calendario» (`.ics` con las citas movidas).

Hecho con FastAPI y Postgres (Neon) en Railway, Claude para leer, Retell para
la voz y Telnyx para la línea. El panel es HTML, CSS y JS sin compilar; la
app web y el panel de Deska son el mismo código. Más detalle en
[docs/10-arquitectura.md](docs/10-arquitectura.md).

## Capturas

| En vivo | Lista trabajada | Ronda para agentes |
|---|---|---|
| ![En vivo](docs/img/en-vivo.png) | ![Lista trabajada](docs/img/lista-trabajada.png) | ![Ronda para agentes](docs/img/agentes.png) |

## Correr tu propio servidor

Variables en [`server/.env.example`](server/.env.example), explicadas en
[docs/60-despliegue.md](docs/60-despliegue.md).

```bash
cd server
uv sync
uv run uvicorn app.main:app --reload                     # servidor local
uv run pytest                                            # pruebas (TEST_DATABASE_URL)
uv run python -m app.voice.setup_retell                  # crear o actualizar el agente de voz
uv run python -m app.voice.setup_retell --import-number  # importar el número de Telnyx
```

Para probar todo sin llaves ni llamadas reales está el
[simulador](scripts/simulador/LEEME.md). En Railway: carpeta raíz `server/`
(trae su `Dockerfile` y `railway.json`).

## Límites del demo

- **Modo seguro** (`DEMO_SAFE_MODE=true`): solo se llama a los números de
  `TEST_PHONE_NUMBERS` y `ALLOWED_DEMO_NUMBERS`.
- Se entra con un **código de acceso** (`ACCESS_CODES`); cada código solo ve
  sus rondas.
- Topes: 20 personas por ronda, 10 rondas por código al día, 150 llamadas al
  día, 5 llamadas a la vez, y solo en horario permitido (por omisión de 8:00
  a 21:00, hora de la Ciudad de México).
- Las rondas se borran a los 7 días.

---

Hecho para el Deskathon 2026 por Bruno Ortiz.
