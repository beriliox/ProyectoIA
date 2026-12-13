import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Header
from fastapi import Path as EnRuta
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

# Direccion de la API: dentro de Compose es el nombre del servicio, nunca localhost
API_URL = os.environ.get("API_URL", "http://api:8000")
app = FastAPI(title="Interfaz del orientador")

SIN_API = {"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."}
CodigoHistorial = Annotated[str | None, Header(alias="X-Codigo-Historial")]


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


# Reenvia a la API tal cual, con su estado y su cuerpo. El codigo del historial viaja en una cabecera,
# nunca en la direccion: las direcciones quedan en los registros de acceso.
def reenviar(metodo, ruta, cuerpo=None, codigo=None):
    cabeceras = {"Content-Type": "application/json"}
    if codigo:
        cabeceras["X-Codigo-Historial"] = codigo
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()
    peticion = urllib.request.Request(API_URL + ruta, data=datos, headers=cabeceras, method=metodo)
    try:
        # El modelo puede tardar: el plazo es mayor que el de la interfaz de la clase
        with urllib.request.urlopen(peticion, timeout=60) as r:
            return JSONResponse(json.loads(r.read()), status_code=r.status)
    except urllib.error.HTTPError as e:
        return JSONResponse(json.loads(e.read()), status_code=e.code)
    except OSError:
        return JSONResponse(SIN_API, status_code=502)


@app.get("/preguntar")
def preguntar(texto: str, x_codigo_historial: CodigoHistorial = None):
    return reenviar("POST", "/consultas", {"pregunta": texto}, x_codigo_historial)


@app.post("/historiales")
def crear_historial(datos: dict):
    return reenviar("POST", "/historiales", datos)


@app.get("/historial")
def ver_historial(x_codigo_historial: CodigoHistorial = None):
    return reenviar("GET", "/historial", codigo=x_codigo_historial)


@app.delete("/historial")
def borrar_historial(x_codigo_historial: CodigoHistorial = None):
    return reenviar("DELETE", "/historial", codigo=x_codigo_historial)


@app.get("/fuentes/{archivo}/{numero}")
def ver_fuente(archivo: Annotated[str, EnRuta(pattern=r"^[\w-]+\.txt$")], numero: int):
    return reenviar("GET", f"/fuentes/{archivo}/{numero}")


# La pagina de React ya compilada (npm run build). Va al final para no tapar las rutas de arriba.
# Las preguntas guardadas son texto de usuarios: React lo escapa (no usar dangerouslySetInnerHTML).
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web" / "dist", html=True, check_dir=False), name="web")
