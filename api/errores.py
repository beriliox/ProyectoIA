import logging

from fastapi.exceptions import RequestValidationError  # 422: Error de validacion, falla de un dato
from starlette.exceptions import HTTPException as StarletteHTTPException  # 404: Not found, no encontré algo. 405: Método incorrecto

from fastapi.responses import JSONResponse  # construir manualmente la respuesta de HTTP con su código y JSON

logger = logging.getLogger("servicio")

CODIGOS = {
  404: "no_encontrado",
  405: "metodo_no_permitido"
}

#MOLDE UNICO
def error(estado, codigo, mensaje, **extra):
  contenido = {"codigo": codigo, "mensaje": mensaje, **extra}
  return JSONResponse(status_code=estado, content=contenido)

#Manejador 1: 404 y 405
async def error_http(request, exc: StarletteHTTPException):
  codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
  return error(exc.status_code, codigo, str(exc.detail))

#Manejador 2: 422
async def entrada_invalida(request, exc: RequestValidationError):
    campos = []
    for e in exc.errors():
        # e["loc"] trae algo como ('body', 'pregunta') o ('path', 'pedido_id').
        # [1:] quita 'body'/'path', e isinstance(p, str) ignora números si el JSON venía roto.
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        campos.append(
            {
                "campo": ".".join(partes) or "cuerpo",
                "problema": e["msg"],
                # NOTA DE PRIVACIDAD: No incluimos e["input"] para no devolver ni loguear datos sensibles
            }
        )
    return error(
        422,
        "entrada_invalida",
        "La peticion no cumple el formato esperado.",
        campos=campos,
    )

#Manejador 3: 500 Internal Server Error
async def error_interno(request, exc: Exception):
    # Registramos el fallo real EN EL SERVIDOR para que los programadores lo investiguen
    logger.error(
        "error interno en %s %s: %s",
        request.method,
        request.url.path,
        type(exc).__name__,
    )
    # SEGURIDAD: Al cliente le damos un mensaje genérico para no filtrar rutas, SQL ni contraseñas
    return error(500, "error_interno", "Ocurrio un error inesperado.")

def registrar(app):
  app.add_exception_handler(StarletteHTTPException, error_http)
  app.add_exception_handler(RequestValidationError, entrada_invalida)
  app.add_exception_handler(Exception, error_interno)