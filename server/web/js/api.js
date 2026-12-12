// Habla con el servidor de Ronda: agrega el código de acceso, pone tiempo
// máximo a cada pedido y convierte cualquier falla en un ApiError con un
// mensaje en español que se puede mostrar tal cual (docs/12-api.md).

import { SERVER_URL } from './config.js'
import { T } from './texts.js'

const TIMEOUT_MS = 15000
const UPLOAD_TIMEOUT_MS = 60000

let accessCode = null

export function setAccessCode(code) {
  accessCode = code
}

export class ApiError extends Error {
  constructor(code, message, status) {
    super(message)
    this.code = code
    this.status = status
  }
}

async function request(method, path, { json, form, blob = false, timeout = TIMEOUT_MS } = {}) {
  const headers = {}
  if (accessCode) headers['X-Access-Code'] = accessCode
  let body
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(json)
  } else if (form) {
    body = form
  }
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeout)
  let res
  try {
    res = await fetch(SERVER_URL + path, { method, headers, body, signal: controller.signal })
  } catch {
    throw new ApiError('network', T.errors.network, 0)
  } finally {
    clearTimeout(timer)
  }
  if (!res.ok) {
    let error = null
    try {
      error = (await res.json()).error
    } catch {
      // Sin cuerpo JSON: se usa el mensaje genérico.
    }
    throw new ApiError(error?.code ?? 'server_error', error?.message ?? T.errors.server, res.status)
  }
  if (blob) return res.blob()
  return res.status === 204 ? null : res.json()
}

const task = (id) => `/v1/tasks/${encodeURIComponent(id)}`

export const api = {
  me: () => request('GET', '/v1/me'),
  listTasks: () => request('GET', '/v1/tasks'),
  createTask: ({ businessName, requestText, file }) => {
    const form = new FormData()
    form.append('business_name', businessName)
    form.append('request_text', requestText)
    if (file) form.append('file', file, file.name)
    return request('POST', '/v1/tasks', { form, timeout: UPLOAD_TIMEOUT_MS })
  },
  getTask: (id, afterEvent = 0) => request('GET', `${task(id)}?after_event=${afterEvent}`),
  patchTask: (id, fields) => request('PATCH', task(id), { json: fields }),
  putPeople: (id, people) => request('PUT', `${task(id)}/people`, { json: people }),
  putSlots: (id, slots) => request('PUT', `${task(id)}/slots`, { json: slots }),
  approve: (id, confirmCount) =>
    request('POST', `${task(id)}/approve`, { json: { confirm_count: confirmCount } }),
  cancel: (id) => request('POST', `${task(id)}/cancel`),
  resultCsv: (id) => request('GET', `${task(id)}/result.csv`, { blob: true }),
  resultIcs: (id) => request('GET', `${task(id)}/result.ics`, { blob: true }),
}
