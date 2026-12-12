// Lo que el panel recuerda entre recargas, en deska.storage (el sandbox no
// tiene localStorage): el código de acceso, el encargo abierto y el último
// «¿Quién llama?». Nada más: el estado de verdad vive en el servidor.

const KEYS = { code: 'access_code', task: 'open_task', business: 'business_name' }

async function get(key) {
  try {
    return await deska.storage.get(key)
  } catch (err) {
    console.warn('storage.get falló:', err.code)
    return null
  }
}

async function set(key, value) {
  try {
    if (value === null || value === undefined) await deska.storage.remove(key)
    else await deska.storage.set(key, value)
  } catch (err) {
    console.warn('storage.set falló:', err.code)
  }
}

export const store = {
  getCode: () => get(KEYS.code),
  setCode: (code) => set(KEYS.code, code),
  getOpenTask: () => get(KEYS.task),
  setOpenTask: (id) => set(KEYS.task, id),
  getBusinessName: () => get(KEYS.business),
  setBusinessName: (name) => set(KEYS.business, name),
}
