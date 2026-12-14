"""La capa HTTP: valida, llama a la logica y traduce los resultados a codigos."""

import logging
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Path
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from . import bd, documentos, historial, logica
from .errores import error, registrar
from .esquemas import (Consulta, ErrorRespuesta, Fuente, HistorialCreado, HistorialVisto, NuevoHistorial, Respuesta,
                       Seccion)

logger = logging.getLogger("orientador")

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
SIN_BASE = {"model": ErrorRespuesta, "description": "La base de datos no esta disponible."}
SATURADO = {"model": ErrorRespuesta, "description": "El modelo esta saturado; reintentar mas tarde."}
LENTO = {"model": ErrorRespuesta, "description": "El modelo no respondio a tiempo."}
SIN_HISTORIAL = {"model": ErrorRespuesta, "description": "No existe un historial con ese codigo."}
NO_EXISTE = "No existe un historial con ese codigo: 0 consultas."

Sesion = Annotated[Session, Depends(bd.abrir_sesion)]
# El codigo va en una cabecera y no en la direccion: las direcciones quedan en los registros de acceso
FORMATO = r"^[A-Za-z0-9]{4}-[A-Za-z0-9]{4}-[A-Za-z0-9]{4}$"
AYUDA = "Codigo del historial, como AAAA-AAAA-AAAA."
CodigoObligatorio = Annotated[str, Header(alias="X-Codigo-Historial", pattern=FORMATO, description=AYUDA)]
CodigoOpcional = Annotated[str | None, Header(alias="X-Codigo-Historial", pattern=FORMATO, description=AYUDA)]


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return {"estado": "ok"}


@app.post(
    "/consultas",
    response_model=Respuesta,
    response_model_exclude_none=True,
    tags=["consultas"],
    summary="Consultar sobre tramites y beneficios",
    responses={404: SIN_HISTORIAL, 422: INVALIDA, 500: INTERNO, 503: SATURADO, 504: LENTO},
)
def consultar(consulta: Consulta, sesion: Sesion, codigo: CodigoOpcional = None):
    """Devuelve la orientacion, las fuentes que cita y el trace_id. Con un codigo de historial, ademas la guarda
    y usa sus ultimas consultas como memoria: se puede preguntar "¿y si gano 900 mil?"."""
    con_base = codigo is not None
    turnos = []
    if codigo:
        try:
            if not historial.existe(sesion, codigo):  # antes de llamar al modelo: un codigo errado no gasta cuota
                raise HTTPException(404, NO_EXISTE)
            turnos = historial.ultimos_turnos(sesion, codigo)  # memoria: las consultas previas de este historial
        except SQLAlchemyError as falla:  # sin base se responde igual, solo que no se guarda
            sesion.rollback()
            logger.error("historial no disponible: %s", type(falla).__name__)
            con_base = False
    texto, fuentes, trace_id, ruta, *calculos = logica.responder(consulta.pregunta, turnos)  # el Gate 2 no calcula
    guardada = None
    if codigo:
        guardada = False
        if con_base:
            try:
                guardada = historial.guardar_consulta(sesion, codigo, consulta.pregunta, texto, fuentes, trace_id)
            except SQLAlchemyError as falla:
                sesion.rollback()
                logger.error("no se guardo la consulta: %s", type(falla).__name__)
    return Respuesta(respuesta=texto, fuentes=fuentes, trace_id=trace_id, ruta=ruta, guardada=guardada,
                     herramientas=(calculos and calculos[0]) or None)


@app.post(
    "/historiales",
    status_code=201,
    response_model=HistorialCreado,
    tags=["historial"],
    summary="Crear un historial con un alias y consentimiento",
    responses={422: INVALIDA, 500: INTERNO, 503: SIN_BASE},
)
def crear_historial(nuevo: NuevoHistorial, sesion: Sesion):
    """No pide RUT, correo ni contrasena. El codigo devuelto se muestra una sola vez."""
    try:
        codigo = historial.crear_historial(sesion, nuevo.alias, nuevo.consentimiento)
    except historial.SinConsentimiento as falta:
        return error(422, "consentimiento_requerido", str(falta))
    return HistorialCreado(alias=historial.ver_historial(sesion, codigo)["alias"], codigo=codigo)


@app.get(
    "/historial",
    response_model=HistorialVisto,
    tags=["historial"],
    summary="Ver el historial de un codigo",
    responses={404: SIN_HISTORIAL, 422: INVALIDA, 500: INTERNO, 503: SIN_BASE},
)
def ver_historial(sesion: Sesion, codigo: CodigoObligatorio):
    """Devuelve el alias y sus consultas guardadas."""
    visto = historial.ver_historial(sesion, codigo)
    if visto is None:
        raise HTTPException(404, NO_EXISTE)
    return visto


@app.delete(
    "/historial",
    response_model=HistorialVisto,
    tags=["historial"],
    summary="Borrar las consultas de un historial",
    responses={404: SIN_HISTORIAL, 422: INVALIDA, 500: INTERNO, 503: SIN_BASE},
)
def borrar_historial(sesion: Sesion, codigo: CodigoObligatorio):
    """Borra las consultas y devuelve el historial, ya en cero. El alias y el codigo se conservan."""
    if not historial.borrar_historial(sesion, codigo):
        raise HTTPException(404, NO_EXISTE)
    return historial.ver_historial(sesion, codigo)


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


@app.get(
    "/fuentes/{archivo}/{numero}",
    response_model=Fuente,
    tags=["fuentes"],
    summary="Leer la seccion del corpus que cita una respuesta",
    responses={404: NO_ENCONTRADO, 422: INVALIDA, 500: INTERNO},
)
def consultar_fuente(
    archivo: Annotated[str, Path(pattern=r"^[\w-]+\.txt$", description="Archivo citado.", examples=["fonasa.txt"])],
    numero: Annotated[int, Path(ge=1, description="Numero de la seccion citada.", examples=[1])],
):
    """Corresponde a una cita como "[1] fonasa.txt, sección 1. Tramos de Fonasa"."""
    fuente = documentos.buscar_fuente(archivo, numero)
    if fuente is None:
        raise HTTPException(404, f"No existe la seccion {numero} de {archivo}.")
    return fuente
