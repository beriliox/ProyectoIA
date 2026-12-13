/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Solo para el servidor de desarrollo (servicio "interfaz-dev" de compose.yml): las peticiones van al servicio "interfaz"
const interfaz = 'http://interfaz:8000'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/preguntar': interfaz, '/historiales': interfaz, '/historial': interfaz, '/fuentes': interfaz } },
  test: { globals: true, environment: 'jsdom', setupFiles: './src/tests/setup.ts' },
})
