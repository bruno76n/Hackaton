# Índice de la documentación

> **Qué cubre:** todos los documentos de Ronda, con una línea de qué tiene
> cada uno.
> **Cómo usarlo:** la primera vez, lee visión, principios, alcance y flujo.
> Después, solo lo que pida la fase en curso (`sesiones/`).

Cada documento empieza con un encabezado: qué cubre, en qué fase se
construye y con qué se conecta. **Cada dato vive en un solo documento;** los
demás lo enlazan en vez de repetirlo.

## Base

| Documento | Qué tiene |
|---|---|
| [Visión](00-vision.md) | Qué es Ronda, para quién, el hackathon y su puntaje, qué no es |
| [Principios](01-principios.md) | Las reglas de producto y de código que no se rompen |
| [Alcance](02-alcance.md) | Qué entra al demo, qué entra si sobra tiempo y qué queda fuera |
| [Flujo](03-flujo.md) | El recorrido completo y los estados del encargo y de cada persona |

## Sistema

| Documento | Qué tiene |
|---|---|
| [Arquitectura](10-arquitectura.md) | Piezas, carpetas, capas, adaptadores y cómo se conecta todo |
| [Datos](11-datos.md) | Tablas, columnas, estados e índices |
| [API](12-api.md) | Endpoints del panel, contratos JSON, errores, CORS y acceso |

## Piezas

| Documento | Qué tiene |
|---|---|
| [Lector](20-lector.md) | De foto, Excel o CSV y texto libre a una lista revisable, con Claude |
| [Llamadas con Retell](21-llamadas-retell.md) | Agente, funciones, variables, buzón, webhooks, despachador y Telnyx |
| [Horarios](22-horarios.md) | Apartar, confirmar y liberar horarios sin que dos personas se encimen |
| [Prompt del agente de voz](23-prompt-agente.md) | El texto exacto del agente y las funciones que usa |
| [Panel de Deska](30-panel-deska.md) | panel.json, reglas del sandbox, pantallas, sondeo y archivos |
| [Diseño y textos](31-diseno-y-textos.md) | Estilo visual y todos los textos de la interfaz |
| [Servidor MCP](40-mcp.md) | Herramientas para agentes (fase F5) |
| [Panel para agentes](41-panel-agentes.md) | Panel con acciones para agentes de Deska (fase F6) |

## Operación

| Documento | Qué tiene |
|---|---|
| [Seguridad y límites](50-seguridad-y-limites.md) | Modo seguro, códigos de acceso, topes, horario de llamadas, firmas y datos personales |
| [Despliegue](60-despliegue.md) | Railway, Neon, variables de entorno, configurar Retell y Telnyx, comandos, lo que pone Bruno |
| [La nube](65-nube.md) | Cómo se trabaja en claude.ai/code: arranque de sesión, reglas de git, Postgres de pruebas, red y variables |
| [Trabajar en local](66-local.md) | Cómo seguir en la Mac: qué instalar, Postgres de pruebas, variables, simulador, paneles en Deska y git |
| [Forma de trabajo](70-forma-de-trabajo.md) | Modo autónomo ligero, qué es «verde», pruebas, commits y bitácora |
| [Entrega y video](80-entrega-y-video.md) | Qué debe mostrar el video, cómo se instala, capturas |
| [Ensayo y grabación](81-ensayo.md) | Lista para el día de grabación: antes, ensayo, toma y después |
| [Para después](90-para-despues.md) | Lo que no entra al demo y cómo se mudaría a Dialmoose |

## Fuera de docs/

- `sesiones/PLAN.md` y un archivo por fase (F0 a F6).
- `bitacora/BITACORA.md`: sesiones, decisiones por revisar, falta de Bruno.
- `referencias/enlaces-oficiales.md`: documentación oficial de cada servicio.
- `referencias/ejemplos/`: archivos de prueba para el lector.
- `scripts/`: arranque en la nube, `probar-servidor.sh` (revisar un
  servidor desplegado), `foto-agenda.mjs` (la foto del video) y
  `simulador/` (probar todo sin llaves; ver su `LEEME.md`).
