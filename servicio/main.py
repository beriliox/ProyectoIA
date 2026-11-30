from fastapi import FastAPI

from servicio import logica
from servicio.esquemas import Consulta, Respuesta

app = FastAPI(
    title="Orientador de tramites y beneficios",
    version="0.1.0",
    description="Orienta sobre Fonasa, el Registro Social de Hogares y beneficios sociales, con sus fuentes. "
    "No realiza tramites ni indica si una persona tiene derecho a un beneficio.",
)


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return {"estado": "ok"}


@app.post("/consultas", response_model=Respuesta, tags=["consultas"], summary="Consultar sobre tramites y beneficios")
def consultar(consulta: Consulta):
    """Devuelve la orientacion, las fuentes que cita y el trace_id de la consulta."""
    texto, fuentes, trace_id = logica.responder(consulta.pregunta)
    return Respuesta(respuesta=texto, fuentes=fuentes, trace_id=trace_id)
