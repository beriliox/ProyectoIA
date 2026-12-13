/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Solo para "npm run dev": las peticiones van a la interfaz que levanta Docker Compose
const interfaz = 'http://127.0.0.1:8081'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/preguntar': interfaz, '/historiales': interfaz, '/historial': interfaz, '/fuentes': interfaz } },
  test: { globals: true, environment: 'jsdom', setupFiles: './src/tests/setup.ts' },
})
