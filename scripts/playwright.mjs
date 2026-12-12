// Carga Playwright para los scripts de esta carpeta. Primero busca el que se
// instala aquí con `npm install` (en la Mac); si no está, usa el que ya viene
// instalado de forma global en la nube de Claude Code.

import { createRequire } from 'node:module'
import { execSync } from 'node:child_process'

function load() {
  try {
    return createRequire(import.meta.url)('playwright')
  } catch {
    const globalRoot = execSync('npm root -g').toString().trim()
    return createRequire(`${globalRoot}/`)('playwright')
  }
}

export const { chromium } = load()
