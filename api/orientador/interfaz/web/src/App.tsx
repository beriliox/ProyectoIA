import { useCallback, useState } from 'react'
import { Consulta } from './components/Consulta'
import { PanelHistorial } from './components/PanelHistorial'

const CLAVE = 'codigo_historial' // sessionStorage: se borra al cerrar la pestaña

export default function App() {
  const [codigo, setCodigo] = useState(() => sessionStorage.getItem(CLAVE))

  const cambiar = useCallback((nuevo: string | null) => {
    if (nuevo) sessionStorage.setItem(CLAVE, nuevo)
    else sessionStorage.removeItem(CLAVE)
    setCodigo(nuevo)
  }, [])

  return (
    <main>
      <h1>Orientador de trámites y beneficios</h1>
      <p>Orienta sobre Fonasa, Registro Social de Hogares, bonos y vivienda. No realiza trámites ni indica si tienes derecho a un beneficio.</p>
      <Consulta codigo={codigo} />
      <PanelHistorial codigo={codigo} alCambiar={cambiar} />
    </main>
  )
}
