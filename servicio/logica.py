# La funcionalidad, sin nada de HTTP. Envuelve el RAG del Gate 2 (src/servicio_rag.py), que no se modifica
# y que ya oculta correo y RUT, filtra inyecciones y registra cada etapa.
import contextvars
import re

_motor = None
# Recoge el trace_id de la consulta en curso, que servicio_rag usa en sus registros
_traza = contextvars.ContextVar("traza", default=None)


# Se construye la primera vez que se usa: arrancar el servicio y abrir /docs no exige la clave
def _obtener_motor():
    global _motor
    if _motor is None:
        from langchain_google_genai import ChatGoogleGenerativeAI

        from src import servicio_rag

        def anotar_traza(registro):
            lista = _traza.get()
            if lista is not None:
                lista.append(servicio_rag.trace_id_var.get())
            return True

        indice = servicio_rag.cargar_indice()
        modelo = ChatGoogleGenerativeAI(model=servicio_rag.MODELO, temperature=0)
        servicio_rag.logger.addFilter(anotar_traza)
        _motor = (servicio_rag, indice, modelo)
    return _motor


SIN_INFORMACION = re.compile(r"no (tengo|cuento con|hay|contiene|incluye|dispongo|alcanza)\b", re.IGNORECASE)


# servicio_rag lista todo lo recuperado; aqui quedan solo las fuentes que la respuesta cita
def separar_citadas(texto_completo, fuentes):
    texto = texto_completo.partition("\n\nFuentes:\n")[0]
    if SIN_INFORMACION.search(texto.split(". ")[0]):  # lo que no se sabe no tiene respaldo
        return re.sub(r"\s*\[[\d,\s]+\]", "", texto), []
    numeros = {int(n) for grupo in re.findall(r"\[([\d,\s]+)\]", texto) for n in re.findall(r"\d+", grupo)}
    return texto, [f"[{n}] {fuentes[n - 1]}" for n in sorted(numeros) if 0 < n <= len(fuentes)]


# Devuelve (texto, fuentes citadas, trace_id)
def responder(pregunta):
    rag, indice, modelo = _obtener_motor()
    traza = []
    marca = _traza.set(traza)
    try:
        completo, fuentes = rag.responder(pregunta, indice, modelo)
    finally:
        _traza.reset(marca)
    texto, citadas = separar_citadas(completo, fuentes)
    return texto, citadas, traza[0]
