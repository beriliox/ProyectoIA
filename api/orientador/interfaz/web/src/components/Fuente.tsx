import { useState } from 'react'
import { llamar } from '../api'

// "[1] fonasa.txt, sección 1. Tramos de Fonasa" -> archivo y número de la sección
const SECCION = /^\[\d+\] ([\w-]+\.txt), sección (\d+)\./

/** Una fuente citada. Al pulsarla muestra el texto de la sección que respalda la respuesta. */
export function Fuente({ texto }: { texto: string }) {
  const [seccion, setSeccion] = useState<string | null>(null)
  const partes = SECCION.exec(texto)
  if (!partes) return <li>{texto}</li>

  async function alternar() {
    if (seccion !== null) return setSeccion(null)
    const r = await llamar<{ texto: string }>('GET', `/fuentes/${partes![1]}/${partes![2]}`, null)
    setSeccion(r.ok ? r.datos.texto : r.mensaje)
  }

  return (
    <li>
      <button type="button" className="enlace" aria-expanded={seccion !== null} onClick={alternar}>
        {texto}
      </button>
      {seccion !== null && <p className="seccion">{seccion}</p>}
    </li>
  )
}
