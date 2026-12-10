# Principios

> **Qué cubre:** las reglas de producto y de código que no se rompen, aunque
> haya prisa.
> **Se construye en:** todas las fases.
> **Se conecta con:** [seguridad y límites](50-seguridad-y-limites.md),
> [arquitectura](10-arquitectura.md), [forma de trabajo](70-forma-de-trabajo.md).

## Producto

1. **Una persona normal lo usa sin ayuda.** Suelta un archivo, escribe un
   encargo, revisa, aprieta un botón. Nada de prompts, configuraciones ni
   palabras técnicas en la interfaz.
2. **Nunca se llama sin que una persona apruebe la lista.** La IA puede
   leer mal un número escrito a mano. Antes de llamar, la persona ve la
   lista exacta y aprueba cuántas llamadas se van a hacer.
3. **El agente no inventa.** No inventa horarios, precios ni datos. Solo
   ofrece horarios que el servidor le da, y lo que no sabe lo anota para el
   negocio.
4. **Dos personas nunca terminan en el mismo horario.** Ver
   [horarios](22-horarios.md). Es la pieza que no puede fallar.
5. **El agente dice de parte de quién llama.** Siempre dice el nombre del
   negocio. Si le preguntan si es una persona o una IA, dice la verdad: es
   el asistente de voz del negocio.
6. **Llamadas que la gente espera.** Confirmaciones, avisos y recordatorios
   a clientes del propio negocio. Si alguien pide que no le llamen, se
   respeta y se marca.

## Código

1. **El servidor es la única fuente de verdad.** El panel muestra y manda
   acciones. Los estados, horarios y resultados solo los cambia el servidor.
2. **La lógica no depende de frameworks.** `server/app/core/` es Python
   puro: reglas de estados, horarios, teléfonos y límites. No importa
   FastAPI, ni Retell, ni la base de datos. Así se prueba fácil y se muda
   fácil.
3. **Los servicios externos van detrás de adaptadores.** Voz
   (`server/app/voice/`) y lector (`server/app/reader/`) tienen una
   interfaz y una implementación. Hoy la voz es Retell; mañana puede ser
   Dialmoose.
4. **Un dato, un lugar.** Textos del panel en `panel/js/texts.js`; textos
   que arma el servidor (eventos, estados, errores) en
   `server/app/core/messages.py`. Límites en `server/app/config.py`. El
   prompt del agente en `server/app/voice/prompt.md`. Nada repetido.
5. **Lo más simple que funcione bien.** Sin colas externas, sin
   microservicios, sin ORM pesado, sin frameworks de frontend. Un servidor,
   una base de datos, un panel de HTML, CSS y JS.
6. **Nombres en inglés, explicaciones en español.** Código, tablas,
   endpoints y funciones en inglés. Comentarios, textos para personas y
   documentos en español.
7. **Nada de secretos en el panel ni en el repositorio.** Las llaves viven
   en variables de entorno del servidor.
