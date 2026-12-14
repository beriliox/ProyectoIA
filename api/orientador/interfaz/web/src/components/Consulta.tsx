import { type FormEvent, useState } from 'react'
import { llamar, type Respuesta, type Resultado } from '../api'
import { Fuente } from './Fuente'

export function Consulta({ codigo }: { codigo: string | null }) {
  const [pregunta, setPregunta] = useState('')
  const [consultando, setConsultando] = useState(false)
  const [resultado, setResultado] = useState<(Resultado<Respuesta> & { conCodigo: boolean }) | null>(null)

  async function consultar(e: FormEvent) {
    e.preventDefault()
    setConsultando(true)
    setResultado(null)
    const ruta = `/preguntar?texto=${encodeURIComponent(pregunta.trim())}`
    setResultado({ ...(await llamar<Respuesta>('GET', ruta, codigo)), conCodigo: codigo !== null })
    setConsultando(false)
  }

  return (
    <section aria-labelledby="titulo-consulta">
      <h2 id="titulo-consulta">Consulta</h2>
      <form onSubmit={consultar}>
        <label htmlFor="q">Tu pregunta</label>
        <input id="q" value={pregunta} maxLength={500} onChange={(e) => setPregunta(e.target.value)}
          placeholder="Ej. ¿Hasta qué ingreso es el tramo B?" />
        <button type="submit" disabled={consultando}>Consultar</button>
      </form>
      <div aria-live="polite">
        {consultando && <p>Consultando...</p>}
        {resultado && !resultado.ok && (
          <p className="error">
            {resultado.mensaje}
            {resultado.estado === 404 && resultado.conCodigo && ' Deja de usar ese código o crea un historial nuevo.'}
          </p>
        )}
        {resultado?.ok && (
          <>
            <p className="respuesta">{resultado.datos.respuesta}</p>
            {resultado.datos.herramientas?.map((h) => (
              <div key={h.herramienta + h.resultado} className="herramienta">
                Herramienta ejecutada: <code>{h.herramienta}</code>
                <p className="respuesta">{h.resultado}</p>
              </div>
            ))}
            {resultado.datos.fuentes.length > 0 && (
              <>
                <h3>Fuentes</h3>
                <ul>{resultado.datos.fuentes.map((f) => <Fuente key={f} texto={f} />)}</ul>
              </>
            )}
            {resultado.datos.ruta && <small>Ruta: {resultado.datos.ruta}. </small>}
            {resultado.conCodigo && (
              <small>{resultado.datos.guardada ? 'Guardada en tu historial.' : 'No se pudo guardar en tu historial.'}</small>
            )}
          </>
        )}
      </div>
    </section>
  )
}
