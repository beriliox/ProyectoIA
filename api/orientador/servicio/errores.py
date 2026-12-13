"""Un unico formato JSON para todos los errores del servicio."""

import logging

from fastapi.exceptions import RequestValidationError  # 422
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException  # 404 y 405

logger = logging.getLogger("orientador")

CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}


def error(estado, codigo, mensaje, headers=None, **extra):
    return JSONResponse(status_code=estado, content={"codigo": codigo, "mensaje": mensaje, **extra}, headers=headers)


async def error_http(request, exc):
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    return error(exc.status_code, codigo, str(exc.detail))


async def entrada_invalida(request, exc):
    campos = []
    for e in exc.errors():
        # loc trae ('body', 'pregunta') o ('path', 'codigo'); con un JSON roto trae un numero
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        # Privacidad: no se devuelve e["input"], que puede traer datos personales
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": e["msg"]})
    return error(422, "entrada_invalida", "La peticion no cumple el formato esperado.", campos=campos)


async def error_interno(request, exc):
    # Al registro va el tipo de falla; al cliente, un mensaje generico
    logger.error("error interno en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error(500, "error_interno", "Ocurrio un error inesperado.")


async def base_no_disponible(request, exc):
    logger.error("base de datos en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error(503, "base_no_disponible", "El historial no esta disponible en este momento.")


# Gemini saturado (429 o 5xx) o sin responder (timeout), ya reintentado: no es un error del servicio
async def modelo_no_disponible(request, exc):
    logger.error("modelo no disponible en %s %s: %s", request.method, request.url.path, exc.motivo)
    if exc.motivo == "sin_respuesta":
        return error(504, "modelo_sin_respuesta", "El modelo no respondio a tiempo. Intenta de nuevo.")
    return error(503, "modelo_saturado", "El modelo esta saturado. Intenta de nuevo en unos segundos.",
                 headers={"Retry-After": "30"})


def registrar(app):
    from .rag_orientador import ModeloNoDisponible

    app.add_exception_handler(ModeloNoDisponible, modelo_no_disponible)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(SQLAlchemyError, base_no_disponible)
    app.add_exception_handler(Exception, error_interno)
