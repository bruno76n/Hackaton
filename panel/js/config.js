// Dirección del servidor de Ronda. Vive aquí sola para cambiarla en un solo lugar.
// En la app web el panel lo sirve el mismo servidor (location.origin); en Deska,
// el host de Railway, que también tiene que estar, exacto, en "network" de panel.json.
export const SERVER_URL = window.deska?.host === 'web' ? location.origin : 'https://ronda-demo.up.railway.app'
