"""La capa HTTP: valida, llama a la logica y traduce los resultados a codigos."""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Path

from . import logica
from .errores import registrar
from .esquemas import Consulta, ErrorRespuesta, Respuesta, Seccion

app = FastAPI(
    title="Orientador de tramites y beneficios",
    version="0.2.0",
    description="Orienta sobre Fonasa, el Registro Social de Hogares y beneficios sociales, con sus fuentes. "
    "No realiza tramites ni indica si una persona tiene derecho a un beneficio.",
)
registrar(app)

INVALIDA = {"model": ErrorRespuesta, "description": "Entrada invalida."}
NO_ENCONTRADO = {"model": ErrorRespuesta, "description": "La seccion no existe."}
INTERNO = {"model": ErrorRespuesta, "description": "Error interno."}


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return {"estado": "ok"}


@app.post(
    "/consultas",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Consultar sobre tramites y beneficios",
    responses={422: INVALIDA, 500: INTERNO},
)
def consultar(consulta: Consulta):
    """Devuelve la orientacion, las fuentes que cita y el trace_id."""
    texto, fuentes, trace_id = logica.responder(consulta.pregunta)
    return Respuesta(respuesta=texto, fuentes=fuentes, trace_id=trace_id)


@app.get(
    "/secciones/{codigo}",
    response_model=Seccion,
    tags=["fuentes"],
    summary="Leer la seccion que respalda una respuesta",
    responses={404: NO_ENCONTRADO, 422: INVALIDA, 500: INTERNO},
)
def consultar_seccion(
    codigo: Annotated[
        str,
        Path(pattern=r"^sec_[0-9]{1,2}$", description="Codigo con formato sec_0.", examples=["sec_12"]),
    ],
):
    """Un codigo bien formado puede no corresponder a ninguna seccion."""
    seccion = logica.buscar_seccion(codigo)
    if seccion is None:
        raise HTTPException(404, f"No existe la seccion {codigo}.")
    return seccion
