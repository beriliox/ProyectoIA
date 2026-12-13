import { type FormEvent, useEffect, useState } from 'react'
import { type Historial, llamar } from '../api'

interface Props {
  codigo: string | null
  alCambiar: (codigo: string | null) => void
}

export function PanelHistorial({ codigo, alCambiar }: Props) {
  const [alias, setAlias] = useState('')
  const [acepta, setAcepta] = useState(false)
  const [existente, setExistente] = useState('')
  const [activo, setActivo] = useState('')
  const [nuevo, setNuevo] = useState('')
  const [historial, setHistorial] = useState<Historial | null>(null)
  const [estado, setEstado] = useState({ texto: '', error: false })

  const avisar = (texto: string, error = false) => setEstado({ texto, error })

  // Al recargar la página con un código guardado, se comprueba que siga existiendo
  useEffect(() => {
    if (!codigo || activo) return
    llamar<Historial>('GET', '/historial', codigo).then((r) => {
      if (r.ok) setActivo(r.datos.alias)
      else alCambiar(null)
    })
  }, [codigo, activo, alCambiar])

  async function crear(e: FormEvent) {
    e.preventDefault()
    if (!acepta) return avisar('Marca el consentimiento para crear el historial.', true)
    const r = await llamar<{ alias: string; codigo: string }>('POST', '/historiales', null,
      { alias: alias.trim(), consentimiento: true })
    if (!r.ok) return avisar(r.mensaje, true)
    setActivo(r.datos.alias)
    setNuevo(r.datos.codigo)
    alCambiar(r.datos.codigo)
    avisar('Historial creado.')
  }

  async function usar(e: FormEvent) {
    e.preventDefault()
    const candidato = existente.trim().toUpperCase()
    const r = await llamar<Historial>('GET', '/historial', candidato)
    if (!r.ok) return avisar(r.mensaje, true)
    setActivo(r.datos.alias)
    setHistorial(r.datos)
    alCambiar(candidato)
    avisar('Código aceptado.')
  }

  async function pedir(metodo: 'GET' | 'DELETE', hecho: string) {
    const r = await llamar<Historial>(metodo, '/historial', codigo)
    if (!r.ok) return avisar(r.mensaje, true)
    setHistorial(r.datos)
    avisar(hecho)
  }

  function borrar() {
    if (confirm('Se borrarán todas las consultas guardadas de este historial. ¿Continuar?'))
      pedir('DELETE', 'Consultas borradas.')
  }

  function salir() {
    alCambiar(null)
    setActivo('')
    setNuevo('')
    setHistorial(null)
    setExistente('')
    avisar('Ya no se guardan tus consultas.')
  }

  return (
    <section aria-labelledby="titulo-historial">
      <h2 id="titulo-historial">Mi historial (opcional)</h2>
      <p>
        Si quieres, guarda tus consultas con un alias inventado. No pide RUT, correo ni contraseña.{' '}
        <strong>No escribas datos personales en tus preguntas.</strong>
      </p>

      {!codigo ? (
        <>
          <form onSubmit={crear}>
            <label htmlFor="alias">Alias (1 a 50 caracteres)</label>
            <input id="alias" value={alias} maxLength={50} placeholder="Ej. Luna" onChange={(e) => setAlias(e.target.value)} />
            <label className="casilla">
              <input type="checkbox" checked={acepta} onChange={(e) => setAcepta(e.target.checked)} />
              Acepto que se guarden mis preguntas y las respuestas en este historial. Puedo verlas y borrarlas cuando quiera.
            </label>
            <button type="submit">Crear historial</button>
          </form>
          <form onSubmit={usar}>
            <label htmlFor="existente">Si ya tienes un código (AAAA-BBBB-CCCC)</label>
            <input id="existente" value={existente} maxLength={14} onChange={(e) => setExistente(e.target.value)} />
            <button type="submit">Usar este código</button>
          </form>
        </>
      ) : (
        <>
          <p>Historial activo: <strong>{activo}</strong>. Tus consultas se guardan automáticamente.</p>
          <button type="button" onClick={() => pedir('GET', '')}>Ver mi historial</button>
          <button type="button" onClick={borrar}>Borrar mis consultas</button>
          <button type="button" onClick={salir}>Dejar de usar el código</button>
        </>
      )}

      {codigo && nuevo && (
        <div className="aviso">
          <p>Este es tu código. <strong>Guárdalo ahora:</strong> no se vuelve a mostrar y no se puede recuperar.</p>
          <p className="codigo">{nuevo}</p>
        </div>
      )}
      <p aria-live="polite" className={estado.error ? 'error' : ''}>{estado.texto}</p>

      {codigo && historial && (historial.consultas.length === 0 ? (
        <p>Todavía no hay consultas guardadas.</p>
      ) : (
        historial.consultas.map((c) => (
          <article key={c.creada_en}>
            <strong>{c.pregunta}</strong>
            <div className="respuesta">{c.respuesta}</div>
            <small>{[c.creada_en, c.fuentes.join(' | ')].filter(Boolean).join(' · ')}</small>
          </article>
        ))
      ))}
    </section>
  )
}
