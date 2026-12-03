import json
import os
import urllib.error
import urllib.request

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

# Direccion de la API: dentro de Compose es el nombre del servicio, nunca localhost
API_URL = os.environ.get("API_URL", "http://api:8000")
app = FastAPI(title="Interfaz del orientador")

PAGINA = """<!doctype html>
<meta charset="utf-8">
<title>Orientador de tramites y beneficios</title>
<h1>Orientador de tramites y beneficios</h1>
<p>Orienta sobre Fonasa, Registro Social de Hogares y beneficios sociales.
No realiza tramites ni indica si tienes derecho a un beneficio.</p>
<input id="q" size="50" placeholder="Escribe tu pregunta (ej. Que exige la PGU?)">
<button onclick="preguntar()">Preguntar</button>
<pre id="r" style="white-space: pre-wrap"></pre>
<script>
async function preguntar() {
  const q = encodeURIComponent(document.getElementById("q").value);
  document.getElementById("r").textContent = "Consultando...";
  const r = await fetch("/preguntar?texto=" + q);
  document.getElementById("r").textContent = JSON.stringify(await r.json(), null, 2);
}
</script>"""


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


@app.get("/preguntar")
def preguntar(texto: str):
    datos = json.dumps({"pregunta": texto}).encode()
    peticion = urllib.request.Request(
        API_URL + "/consultas",
        data=datos,
        headers={"Content-Type": "application/json"},
    )
    try:
        # El modelo puede tardar: el plazo es mayor que el de la interfaz de la clase
        with urllib.request.urlopen(peticion, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return JSONResponse(json.loads(e.read()), status_code=e.code)
    except OSError:
        return JSONResponse(
            {"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."},
            status_code=502,
        )
