# Textos de entrega

> Para copiar y pegar en el formulario del Deskathon y en la revisión de los
> paneles en Deska. Los enlaces y el código se pegan a mano al final.

## Nombre y frase

**Ronda**

Das tu lista y lo que necesitas. Te regresamos la lista trabajada.

## Descripción corta (máximo 280 caracteres)

<!-- corta:inicio -->
Ronda hace tus llamadas. Das la foto de tu agenda y un pedido en una frase; un agente arma el plan, apruebas y un agente de voz por persona llama a todos a la vez y se reparten los horarios. Recibes la lista trabajada y las citas nuevas para tu calendario.
<!-- corta:fin -->

## Descripción larga (máximo 1 200 caracteres)

<!-- larga:inicio -->
Ronda es para consultorios, salones, talleres y escuelas: cualquiera con una agenda y gente a quien llamar. Si la doctora amanece enferma, la recepcionista le toma foto a la agenda y escribe «pásalos al jueves en la tarde». Eso es todo.

Por dentro trabajan varios agentes. Un agente lector (Claude) lee la foto, Excel o CSV y el pedido, y arma el plan: a quién llamar, qué horarios ofrecer y qué decir; marca teléfonos incompletos o repetidos. La persona revisa y aprueba; nadie recibe una llamada antes. Luego un agente de voz por persona (Retell) llama a todos al mismo tiempo y usa herramientas: consulta horarios libres, aparta, confirma y registra el resultado. Se coordinan por los horarios compartidos: apartar es atómico en Postgres, así que nunca se da la misma cita dos veces.

Todo se ve en vivo y al final recibes la lista trabajada, para guardarla en Excel y agregar las citas movidas a tu calendario. Es app web y panel de Deska, y trae un servidor MCP y el panel «Ronda para agentes» para que cualquier agente de Deska la use.
<!-- larga:fin -->

## Los agentes y cómo se coordinan

1. **Agente lector (Claude):** lee la lista y el pedido y decide el plan: a quién llamar, qué horarios ofrecer y qué decir.
2. **Agentes de voz (Retell), uno por persona y todos a la vez:** platican, deciden qué ofrecer y usan herramientas para consultar, apartar y confirmar horarios y registrar el resultado.
3. **Se coordinan por los horarios compartidos:** apartar es atómico en Postgres; si dos piden el mismo horario, uno lo gana y el otro ofrece otro al instante. Lo no confirmado se libera solo.
4. **Otros agentes usan Ronda:** con el servidor MCP y el panel «Ronda para agentes», un agente de Deska crea la ronda, la muestra para aprobarla y la sigue hasta el resumen.

## Enlaces

- Repositorio: https://github.com/bruno76n/Hackaton
- App web: https://ronda-demo.up.railway.app
- Video: [pegar enlace]

## Código para jueces

Código de acceso: [pegar código]

Para probar Ronda desde Claude en la web: **Personalizar › Conectores ›
Agregar › Personalizado › Web**, nombre «Ronda» y la dirección
`https://ronda-demo.up.railway.app/mcp/<código de arriba>`. Luego, en un chat:
«Aquí está la agenda de hoy del consultorio de la Dra. Ruiz. La doctora no
viene: muéstrame la lista en Ronda y, cuando te diga que sí, pásalos al jueves
en la tarde».

> Nota para Bruno: créalo en `ACCESS_CODES` en Railway (por ejemplo
> `jueces:<código>`) antes de pegarlo aquí. No lo subas al repositorio.

## Revisión de Deska: `panel/` («Ronda»)

**Qué hace:** das la foto de tu agenda (o un Excel o CSV) y lo que necesitas
en una frase. Ronda arma la lista de llamadas, la revisas y apruebas, un
agente de voz les llama a todos al mismo tiempo y te regresa la lista
trabajada, con las citas movidas para tu calendario.

**Por qué necesita red:** su único host es el servidor de Ronda
(`ronda-demo.up.railway.app`). Ahí se lee la lista, se hacen las llamadas y
se guardan los resultados; el panel solo muestra y manda acciones.

**Qué hace con los datos:** manda al servidor de Ronda la foto o el archivo,
el pedido y el código de acceso. El servidor guarda nombres, teléfonos y
resultados de las llamadas solo para esa ronda y los borra a los 7 días. En
el almacenamiento del panel guarda el código de acceso, la ronda abierta y el
nombre del negocio, para no pedirlos otra vez. No usa otros servicios ni
rastreo.

## Revisión de Deska: `panel-agents/` («Ronda para agentes»)

**Qué hace:** es el tablero de Ronda para agentes. Un agente (por ejemplo
Claude Code con el MCP de Ronda) pone aquí la lista de llamadas para que la
persona la revise y la apruebe en el lienzo, y luego la va llenando con lo
que contestó cada persona.

**Red:** ninguna. No se conecta a nada; quien habla con el servidor de Ronda
es el agente, no el panel.

**Qué guarda:** solo el tablero (la ronda que se muestra y la anterior, para
Deshacer) en el almacenamiento del panel.

**Acciones:**
- `show_task` (escritura): muestra una lista por aprobar: el encargo, las
  personas y los horarios. Reemplaza lo que había; se recupera con Deshacer.
- `read_approval` (lectura): dice si la persona aprobó, cuántas quedaron
  para llamar y a quién quitó.
- `update_rows` (escritura): actualiza el estado y el detalle de cada
  persona, el estado del encargo, el resumen y los avisos. Si el id no es el
  del tablero, no cambia nada.
- `read_task` (lectura): lee todo lo que muestra el tablero.
- `clear_task` (escritura): vacía el tablero; se recupera con Deshacer.

**Qué cambió (0.2.0):** identidad visual nueva de Ronda; mismas acciones.
