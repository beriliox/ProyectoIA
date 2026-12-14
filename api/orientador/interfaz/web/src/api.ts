export interface Guardada {
  pregunta: string
  respuesta: string
  fuentes: string[]
  creada_en: string
}
export interface Historial {
  alias: string
  consultas: Guardada[]
}
export interface Respuesta {
  respuesta: string
  fuentes: string[]
  ruta?: string
  herramientas?: { herramienta: string; resultado: string }[]
  guardada?: boolean
}
export type Resultado<T> = { ok: true; datos: T } | { ok: false; estado: number; mensaje: string }

/** Llama a la interfaz. El código del historial viaja en una cabecera, nunca en la dirección. */
export async function llamar<T>(metodo: string, ruta: string, codigo: string | null, cuerpo?: object): Promise<Resultado<T>> {
  const headers: Record<string, string> = codigo ? { 'X-Codigo-Historial': codigo } : {}
  if (cuerpo) headers['Content-Type'] = 'application/json'
  try {
    const r = await fetch(ruta, { method: metodo, headers, body: cuerpo && JSON.stringify(cuerpo) })
    const datos = await r.json()
    if (r.ok) return { ok: true, datos }
    return { ok: false, estado: r.status, mensaje: datos.mensaje || 'No se pudo completar la acción.' }
  } catch {
    return { ok: false, estado: 0, mensaje: 'No se pudo contactar al servicio.' }
  }
}
