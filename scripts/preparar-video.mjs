// Prepara todo lo del video con un solo comando, a partir de la lista de los
// familiares que van a contestar (Nombre, Teléfono, Papel):
//   - la agenda de hoy con sus números (CSV) y su foto de libreta (PNG),
//   - la línea para Railway con los números permitidos en modo seguro,
//   - el pedido que se escribe en el panel,
//   - un mensaje de WhatsApp por familiar con su papel exacto.
// Todo lo que escribe termina en .local.* y no se sube (ver .gitignore).
//
// Uso:
//   node scripts/preparar-video.mjs referencias/ejemplos/familia.local.csv
//     [--hora 17:30]               a qué hora vas a pulsar «Llamar» (para los mensajes)
//     [--desde "+1 ..."]           el número que llama (o la variable RONDA_NUMERO_QUE_LLAMA)
//     [--ensayo]                   agenda de ensayo: solo los papeles aparta y clave
//
// Papeles: aparta, clave, cancela, no-contesta, viernes (ver docs/81-ensayo.md).

import fs from 'node:fs'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const ROLES = ['aparta', 'clave', 'cancela', 'no-contesta', 'viernes']
const REASONS = ['Limpieza', 'Revisión', 'Consulta general', 'Resultados', 'Primera vez']
const TITLE = 'Dra. Ana Ruiz - citas de hoy'
const REQUEST = 'La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a 7.'
const DEFAULT_MAX_CONCURRENT = 5
// La sexta fila: un teléfono de 9 dígitos que la revisión marca en rosa y no se llama.
const BROKEN_ROW = { Nombre: 'Pedro Sánchez', 'Teléfono': '33 1234 567', Motivo: 'Revisión' }

const scriptsDir = path.dirname(fileURLToPath(import.meta.url))

function fail(message) {
  console.error(`\n✘ ${message}\n`)
  process.exit(1)
}

// ---------- Argumentos ----------

const args = process.argv.slice(2)
const options = { hora: '', desde: process.env.RONDA_NUMERO_QUE_LLAMA || '', ensayo: false }
let csvPath = ''
for (let i = 0; i < args.length; i++) {
  const arg = args[i]
  if (arg === '--ensayo') options.ensayo = true
  else if (arg === '--hora' || arg === '--desde') options[arg.slice(2)] = args[++i] ?? ''
  else if (!csvPath) csvPath = arg
  else fail(`No entiendo «${arg}».`)
}
if (!csvPath) {
  fail('Uso: node scripts/preparar-video.mjs referencias/ejemplos/familia.local.csv [--hora 17:30] [--desde "+1 ..."] [--ensayo]')
}
if (!fs.existsSync(csvPath)) fail(`No encuentro ${csvPath}. Copia familia.ejemplo.csv a familia.local.csv y pon los números reales.`)
if (options.hora && !/^\d{1,2}:\d{2}$/.test(options.hora)) fail('--hora va como 17:30.')

// ---------- Teléfonos (mismas reglas que server/app/core/phones.py, solo México) ----------

function normalizeMx(raw) {
  const text = (raw || '').trim()
  if (!/^[+\d\s\-().]+$/.test(text)) return null
  let digits = text.replace(/\D/g, '')
  if (text.startsWith('+')) {
    if (!digits.startsWith('52')) return null
    digits = digits.slice(2)
  } else if (digits.length === 12 && digits.startsWith('52')) {
    digits = digits.slice(2)
  }
  if (digits.length !== 10 || '01'.includes(digits[0])) return null
  return `+52${digits}`
}

function display(e164) {
  const local = e164.slice(3)
  const split = ['33', '55', '56', '81'].includes(local.slice(0, 2)) ? 2 : 3
  const area = local.slice(0, split)
  const rest = local.slice(split)
  return `${area} ${rest.slice(0, -4)} ${rest.slice(-4)}`
}

// ---------- Leer la lista de la familia ----------

const [headerLine, ...lines] = fs.readFileSync(csvPath, 'utf8').replace(/^﻿/, '').trim().split(/\r?\n/)
const header = headerLine.split(',').map((c) => c.trim())
for (const column of ['Nombre', 'Teléfono', 'Papel']) {
  if (!header.includes(column)) fail(`A ${csvPath} le falta la columna «${column}». Debe ser: Nombre,Teléfono,Papel`)
}

const family = []
const problems = []
lines.forEach((line, index) => {
  if (!line.trim()) return
  const cells = line.split(',').map((c) => c.trim())
  const row = Object.fromEntries(header.map((c, i) => [c, cells[i] ?? '']))
  const where = `Renglón ${index + 2} (${row.Nombre || 'sin nombre'})`
  const role = row.Papel.toLowerCase()
  const e164 = normalizeMx(row['Teléfono'])
  if (!row.Nombre) problems.push(`${where}: falta el nombre.`)
  if (!e164) problems.push(`${where}: el teléfono «${row['Teléfono']}» no es un celular de México de 10 dígitos.`)
  if (!ROLES.includes(role)) problems.push(`${where}: el papel «${row.Papel}» no existe. Usa uno de: ${ROLES.join(', ')}.`)
  family.push({ name: row.Nombre, first: row.Nombre.split(/\s+/)[0], e164, role })
})
for (const role of ROLES) {
  const holders = family.filter((p) => p.role === role)
  if (holders.length > 1) problems.push(`El papel «${role}» lo tienen ${holders.length} personas; va una por papel.`)
}
const seen = new Map()
for (const person of family) {
  if (!person.e164) continue
  if (seen.has(person.e164)) problems.push(`${person.name} y ${seen.get(person.e164)} tienen el mismo teléfono.`)
  seen.set(person.e164, person.name)
}
if (problems.length) fail(`Hay que corregir ${csvPath}:\n  - ${problems.join('\n  - ')}`)

const wanted = options.ensayo ? ['aparta', 'clave'] : ROLES
const missing = wanted.filter((role) => !family.some((p) => p.role === role))
if (missing.length) fail(`Falta quién haga ${missing.map((r) => `«${r}»`).join(' y ')}.`)
const cast = wanted.map((role) => family.find((p) => p.role === role))

// ---------- Agenda (CSV) y foto ----------

const prefix = options.ensayo ? 'agenda-ensayo' : 'agenda-video'
const outDir = path.dirname(csvPath)
const agendaCsv = path.join(outDir, `${prefix}.local.csv`)
const agendaPng = path.join(outDir, `${prefix}.local.png`)

const slotTime = (i) => {
  const minutes = 10 * 60 + i * 30
  return `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, '0')}`
}
const agenda = cast.map((p, i) => ({ Nombre: p.name, 'Teléfono': display(p.e164), Hora: slotTime(i), Motivo: REASONS[i] }))
if (!options.ensayo) agenda.push({ ...BROKEN_ROW, Hora: slotTime(agenda.length) })
const appointmentOf = new Map(cast.map((p, i) => [p.role, agenda[i].Hora]))

const csvText = ['Nombre,Teléfono,Hora,Motivo', ...agenda.map((r) => [r.Nombre, r['Teléfono'], r.Hora, r.Motivo].join(','))].join('\n')
fs.writeFileSync(agendaCsv, `${csvText}\n`)

const photo = spawnSync(process.execPath, [path.join(scriptsDir, 'foto-agenda.mjs'), agendaCsv, agendaPng, TITLE], {
  encoding: 'utf8',
})
const photoOk = photo.status === 0
const photoNotes = `${photo.stdout || ''}${photo.stderr || ''}`.trim()

// ---------- Mensajes ----------

const caller = options.desde.trim()
const callerText = caller
  ? `un número de Estados Unidos (${caller})`
  : 'un número de Estados Unidos ([NÚMERO QUE LLAMA: termina en 0564, pásalo con --desde])'
const when = options.hora ? `Hoy a las ${options.hora}` : 'Hoy, cuando te avise por aquí,'
const intro = (p) =>
  `¡Hola, ${p.first}! ${when} te va a llamar ${callerText}. Es para mi video del hackathon: una asistente le llama a los pacientes de una doctora para cambiarles la cita. Para la llamada tú eres paciente y tu cita era hoy a las ${appointmentOf.get(p.role)}.`

const scripts = {
  aparta: (p) =>
    `${intro(p)} Contesta al primer timbre. Cuando te pregunte, pide el jueves a las 4. Acepta lo que te diga y despídete. ¡Gracias!`,
  clave: (p) =>
    `${intro(p)} Tú tienes el papel más importante: déjalo sonar 4 o 5 veces antes de contestar. Cuando te ofrezca horarios, pregunta: "¿No tiene el jueves a las 4?". Te va a decir que ya no está; acepta lo que te ofrezca y despídete. Ponlo en altavoz junto a mí, que esa es la llamada que se oye en el video. ¡Gracias!`,
  cancela: (p) =>
    `${intro(p)} Contesta normal y, cuando te ofrezca otro día, dile que mejor cancelas tu cita, que esta semana no puedes. Despídete y listo. ¡Gracias!`,
  'no-contesta': (p) =>
    `${intro(p)} Tu papel es el más fácil: NO contestes. Déjalo sonar hasta que se corte. Solo te marca una vez, pero si por algo vuelve a sonar, tampoco contestes. ¡Gracias!`,
  viernes: (p) =>
    `${intro(p)} Contesta normal y, cuando te pregunte, pide el viernes en la tarde, a las 6 si se puede. Acepta lo que te diga y despídete. ¡Gracias!`,
}

// ---------- Salida ----------

const numbers = cast.map((p) => p.e164)
const rule = (title) => console.log(`\n── ${title} ${'─'.repeat(Math.max(0, 60 - title.length))}`)

console.log(options.ensayo ? '\nEnsayo: agenda de 2 filas (aparta y clave).' : '\nPaquete del video listo.')
rule('Archivos (no se suben)')
console.log(`Agenda: ${agendaCsv} (${agenda.length} citas${options.ensayo ? '' : ', la última con un teléfono incompleto a propósito'})`)
if (photoOk) {
  console.log(`Foto:   ${agendaPng}`)
  const warning = photoNotes.split('\n').filter((l) => l.startsWith('Aviso'))
  if (warning.length) console.log(warning.join('\n'))
} else {
  console.log(`✘ La foto no salió. Usa la agenda en CSV o vuelve a intentarlo. Detalle:\n${photoNotes}`)
}

rule('Para Railway (Variables del servicio)')
console.log(`ALLOWED_DEMO_NUMBERS=${numbers.join(',')}`)
console.log('(Reemplaza el valor que tenga. Tu número va aparte, en TEST_PHONE_NUMBERS. DEMO_SAFE_MODE se queda en true.)')
if (numbers.length > DEFAULT_MAX_CONCURRENT) {
  console.log(
    `Aviso: son ${numbers.length} números y MAX_CONCURRENT_CALLS es ${DEFAULT_MAX_CONCURRENT} por omisión. Súbelo en Railway a MAX_CONCURRENT_CALLS=${numbers.length} para que suenen todos a la vez.`,
  )
}

rule('El pedido (se escribe en el panel)')
console.log(REQUEST)

rule('Mensajes de WhatsApp')
if (!caller) console.log('Aviso: falta el número que llama. Corre otra vez con --desde "+1 ..." o pon RONDA_NUMERO_QUE_LLAMA.\n')
for (const person of cast) {
  console.log(`Para ${person.name} (${person.role}, ${display(person.e164)}):`)
  console.log(`${scripts[person.role](person)}\n`)
}
console.log('Lista de ensayo y de la toma: docs/81-ensayo.md')
if (!photoOk) process.exit(2)
