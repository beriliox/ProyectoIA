import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'
import App from '../App'

const FUENTE = '[1] fonasa.txt, sección 1. Tramos de Fonasa'
const CODIGO = 'AAAA-BBBB-CCCC'

/** Reemplaza fetch: responde según "MÉTODO ruta" y anota lo que se pidió. */
function servicio(respuestas: Record<string, [number, object]>) {
  const pedidos = vi.fn(async (url: string, opciones: RequestInit) => {
    const [estado, cuerpo] = respuestas[`${opciones.method} ${url.split('?')[0]}`]
    return new Response(JSON.stringify(cuerpo), { status: estado })
  })
  vi.stubGlobal('fetch', pedidos)
  return pedidos
}

async function preguntar(texto: string) {
  await userEvent.type(screen.getByLabelText('Tu pregunta'), texto)
  await userEvent.click(screen.getByRole('button', { name: 'Consultar' }))
}

afterEach(() => vi.unstubAllGlobals())

test('al consultar muestra la respuesta, y cada fuente abre el texto de su sección', async () => {
  servicio({
    'GET /preguntar': [200, { respuesta: 'El tramo B llega hasta $553.553 [1].', fuentes: [FUENTE], ruta: 'tramite' }],
    'GET /fuentes/fonasa.txt/1': [200, { texto: 'Texto de la sección de tramos' }],
  })
  render(<App />)
  await preguntar('¿tramo B?')
  expect(await screen.findByText(/llega hasta/)).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: FUENTE }))
  expect(await screen.findByText('Texto de la sección de tramos')).toBeInTheDocument()
})

test('muestra el mensaje de error del servicio', async () => {
  servicio({ 'GET /preguntar': [503, { mensaje: 'El modelo esta saturado.' }] })
  render(<App />)
  await preguntar('¿tramo B?')
  expect(await screen.findByText('El modelo esta saturado.')).toBeInTheDocument()
})

test('sin consentimiento no se llama al servicio', async () => {
  const pedidos = servicio({})
  render(<App />)
  await userEvent.type(screen.getByLabelText(/Alias/), 'Luna')
  await userEvent.click(screen.getByRole('button', { name: 'Crear historial' }))
  expect(screen.getByText('Marca el consentimiento para crear el historial.')).toBeInTheDocument()
  expect(pedidos).not.toHaveBeenCalled()
})

test('crea el historial, muestra el código y lo envía en la cabecera, no en la dirección', async () => {
  const pedidos = servicio({
    'POST /historiales': [201, { alias: 'Luna', codigo: CODIGO }],
    'GET /preguntar': [200, { respuesta: 'Hola', fuentes: [], guardada: true }],
  })
  render(<App />)
  await userEvent.type(screen.getByLabelText(/Alias/), 'Luna')
  await userEvent.click(screen.getByRole('checkbox'))
  await userEvent.click(screen.getByRole('button', { name: 'Crear historial' }))
  expect(await screen.findByText(CODIGO)).toBeInTheDocument()
  await preguntar('hola que tal')
  expect(await screen.findByText('Guardada en tu historial.')).toBeInTheDocument()
  const [url, opciones] = pedidos.mock.lastCall!
  expect(url).not.toContain(CODIGO)
  expect(opciones.headers).toEqual({ 'X-Codigo-Historial': CODIGO })
})

test('ver y borrar el historial', async () => {
  sessionStorage.setItem('codigo_historial', CODIGO)
  vi.stubGlobal('confirm', () => true)
  const consulta = { pregunta: '¿Qué es el RSH?', respuesta: 'Un registro.', fuentes: [], creada_en: '2026-01-01' }
  servicio({
    'GET /historial': [200, { alias: 'Luna', consultas: [consulta] }],
    'DELETE /historial': [200, { alias: 'Luna', consultas: [] }],
  })
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Ver mi historial' }))
  expect(await screen.findByText('¿Qué es el RSH?')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Borrar mis consultas' }))
  expect(await screen.findByText('Todavía no hay consultas guardadas.')).toBeInTheDocument()
})

test('muestra qué herramienta de cálculo se ejecutó y lo que devolvió', async () => {
  const herramientas = [{ herramienta: 'calcular_tramo_fonasa', resultado: 'Tramo B con 4 cargas.' }]
  servicio({ 'GET /preguntar': [200, { respuesta: 'Te corresponde el Tramo B.', fuentes: [], herramientas }] })
  render(<App />)
  await preguntar('¿mi tramo?')
  expect(await screen.findByText('calcular_tramo_fonasa')).toBeInTheDocument()
  expect(screen.getByText('Tramo B con 4 cargas.')).toBeInTheDocument()
})
