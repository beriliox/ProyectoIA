import json
import os
import urllib.error
import urllib.request
from typing import Annotated

from fastapi import FastAPI, Header
from fastapi.responses import HTMLResponse, JSONResponse

# Direccion de la API: dentro de Compose es el nombre del servicio, nunca localhost
API_URL = os.environ.get("API_URL", "http://api:8000")
app = FastAPI(title="Interfaz del orientador")

# Todo texto que viene de la API o de una persona se inserta con textContent, nunca con innerHTML:
# las preguntas guardadas en el historial son texto de usuarios.
PAGINA = """<!doctype html>
<html lang="es">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Orientador de tramites y beneficios</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 760px; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; }
  fieldset { margin: 1.5rem 0; padding: 1rem; }
  input[type=text] { padding: .4rem; width: 100%; box-sizing: border-box; margin: .25rem 0 .75rem; }
  button { padding: .4rem .9rem; margin: .25rem .25rem .25rem 0; }
  .codigo { font: bold 1.4rem monospace; background: #fff6d6; border: 2px solid #d9a400; padding: .5rem 1rem;
            display: inline-block; letter-spacing: .1em; user-select: all; }
  .aviso { background: #fff6d6; padding: .5rem 1rem; border-left: 4px solid #d9a400; }
  .error { color: #a40000; }
  .consulta { border-top: 1px solid #ccc; padding: .5rem 0; }
  .consulta small { color: #555; }
  #respuesta { white-space: pre-wrap; }
</style>
<h1>Orientador de tramites y beneficios</h1>
<p>Orienta sobre Fonasa, Registro Social de Hogares y beneficios sociales.
No realiza tramites ni indica si tienes derecho a un beneficio.</p>

<fieldset>
  <legend>Consulta</legend>
  <label for="q">Tu pregunta</label>
  <input id="q" type="text" maxlength="500" placeholder="Ej. Cuanto plazo tengo para cobrar el bono por hijo?">
  <button type="button" id="preguntar">Preguntar</button>
  <div id="respuesta" aria-live="polite"></div>
</fieldset>

<fieldset>
  <legend>Mi historial (opcional)</legend>
  <p>Si quieres, guarda tus consultas con un alias inventado. No pide RUT, correo ni contrasena.
  <strong>No escribas datos personales en tus preguntas.</strong></p>

  <div id="sin-codigo">
    <label for="alias">Alias (1 a 50 caracteres)</label>
    <input id="alias" type="text" maxlength="50" placeholder="Ej. Luna">
    <label><input id="consentimiento" type="checkbox"> Acepto que se guarden mis preguntas y las respuestas en este historial.
      Puedo verlas y borrarlas cuando quiera.</label><br>
    <button type="button" id="crear">Crear historial</button>
    <p>Si ya tienes un codigo:</p>
    <label for="codigo-existente">Codigo (AAAA-BBBB-CCCC)</label>
    <input id="codigo-existente" type="text" maxlength="14" placeholder="AAAA-BBBB-CCCC">
    <button type="button" id="usar">Usar este codigo</button>
  </div>

  <div id="con-codigo" hidden>
    <p>Historial activo: <strong id="alias-activo"></strong>. Tus consultas se guardan automaticamente.</p>
    <button type="button" id="ver">Ver mi historial</button>
    <button type="button" id="borrar">Borrar mis consultas</button>
    <button type="button" id="salir">Dejar de usar el codigo</button>
  </div>

  <div id="codigo-nuevo" hidden class="aviso">
    <p>Este es tu codigo. <strong>Guardalo ahora:</strong> no se vuelve a mostrar y no se puede recuperar.</p>
    <p><span class="codigo" id="codigo-valor"></span></p>
  </div>
  <p id="estado" aria-live="polite"></p>
  <div id="historial"></div>
</fieldset>

<script>
const $ = (id) => document.getElementById(id);
const CLAVE = "codigo_historial";  // sessionStorage: se borra al cerrar la pestana
let codigo = sessionStorage.getItem(CLAVE);

function cabeceras() {
  return codigo ? { "X-Codigo-Historial": codigo } : {};
}
function mostrarEstado(texto, esError) {
  $("estado").textContent = texto;
  $("estado").className = esError ? "error" : "";
}
async function llamar(metodo, ruta, cuerpo) {
  const opciones = { method: metodo, headers: cabeceras() };
  if (cuerpo) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(cuerpo);
  }
  const r = await fetch(ruta, opciones);
  return { ok: r.ok, estado: r.status, datos: await r.json() };
}
function mensaje(datos) {
  return datos.mensaje || "No se pudo completar la accion.";
}

function pintarPanel(alias) {
  const activo = Boolean(codigo);
  $("sin-codigo").hidden = activo;
  $("con-codigo").hidden = !activo;
  if (alias) $("alias-activo").textContent = alias;
  if (!activo) $("historial").replaceChildren();
}

async function preguntar() {
  const texto = $("q").value.trim();
  const caja = $("respuesta");
  caja.replaceChildren();
  caja.textContent = "Consultando...";
  const r = await llamar("GET", "/preguntar?texto=" + encodeURIComponent(texto));
  caja.replaceChildren();
  if (!r.ok) {
    const p = document.createElement("p");
    p.className = "error";
    p.textContent = mensaje(r.datos);
    caja.append(p);
    if (r.estado === 404 && codigo) mostrarEstado("Ese codigo no existe. Deja de usarlo o crea un historial nuevo.", true);
    return;
  }
  const texto_respuesta = document.createElement("p");
  texto_respuesta.textContent = r.datos.respuesta;
  caja.append(texto_respuesta);
  if (r.datos.fuentes.length) {
    const lista = document.createElement("ul");
    for (const f of r.datos.fuentes) {
      const li = document.createElement("li");
      li.textContent = f;
      lista.append(li);
    }
    const titulo = document.createElement("strong");
    titulo.textContent = "Fuentes";
    caja.append(titulo, lista);
  }
  if (r.datos.ruta) {
    const ruta = document.createElement("small");
    ruta.textContent = "Ruta: " + r.datos.ruta;
    caja.append(ruta, document.createElement("br"));
  }
  if (codigo) {
    const nota = document.createElement("small");
    nota.textContent = r.datos.guardada ? "Guardada en tu historial." : "No se pudo guardar en tu historial.";
    caja.append(nota);
  }
}

async function crear() {
  const alias = $("alias").value.trim();
  if (!$("consentimiento").checked) { mostrarEstado("Marca el consentimiento para crear el historial.", true); return; }
  const r = await llamar("POST", "/historiales", { alias: alias, consentimiento: true });
  if (!r.ok) { mostrarEstado(mensaje(r.datos), true); return; }
  codigo = r.datos.codigo;
  sessionStorage.setItem(CLAVE, codigo);
  $("codigo-valor").textContent = codigo;
  $("codigo-nuevo").hidden = false;
  mostrarEstado("Historial creado.", false);
  pintarPanel(r.datos.alias);
}

async function usar() {
  const candidato = $("codigo-existente").value.trim().toUpperCase();
  codigo = candidato;
  const r = await llamar("GET", "/historial");
  if (!r.ok) { codigo = null; mostrarEstado(mensaje(r.datos), true); return; }
  sessionStorage.setItem(CLAVE, codigo);
  $("codigo-nuevo").hidden = true;
  mostrarEstado("Codigo aceptado.", false);
  pintarPanel(r.datos.alias);
  pintarHistorial(r.datos);
}

function pintarHistorial(datos) {
  const caja = $("historial");
  caja.replaceChildren();
  if (!datos.consultas.length) {
    const vacio = document.createElement("p");
    vacio.textContent = "Todavia no hay consultas guardadas.";
    caja.append(vacio);
    return;
  }
  for (const c of datos.consultas) {
    const div = document.createElement("div");
    div.className = "consulta";
    const pregunta = document.createElement("strong");
    pregunta.textContent = c.pregunta;
    const respuesta = document.createElement("div");
    respuesta.textContent = c.respuesta;
    const pie = document.createElement("small");
    pie.textContent = [c.creada_en, c.fuentes.join(" | ")].filter(Boolean).join(" · ");
    div.append(pregunta, respuesta, pie);
    caja.append(div);
  }
}

async function ver() {
  const r = await llamar("GET", "/historial");
  if (!r.ok) { mostrarEstado(mensaje(r.datos), true); return; }
  mostrarEstado("", false);
  pintarHistorial(r.datos);
}

async function borrar() {
  if (!confirm("Se borraran todas las consultas guardadas de este historial. ¿Continuar?")) return;
  const r = await llamar("DELETE", "/historial");
  if (!r.ok) { mostrarEstado(mensaje(r.datos), true); return; }
  mostrarEstado("Consultas borradas.", false);
  pintarHistorial(r.datos);
}

function salir() {
  codigo = null;
  sessionStorage.removeItem(CLAVE);
  $("codigo-nuevo").hidden = true;
  mostrarEstado("Ya no se guardan tus consultas.", false);
  pintarPanel();
}

$("preguntar").addEventListener("click", preguntar);
$("q").addEventListener("keydown", (e) => { if (e.key === "Enter") preguntar(); });
$("crear").addEventListener("click", crear);
$("usar").addEventListener("click", usar);
$("ver").addEventListener("click", ver);
$("borrar").addEventListener("click", borrar);
$("salir").addEventListener("click", salir);
if (codigo) {
  llamar("GET", "/historial").then((r) => {
    if (r.ok) { pintarPanel(r.datos.alias); } else { codigo = null; sessionStorage.removeItem(CLAVE); pintarPanel(); }
  });
}
</script>"""

SIN_API = {"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."}
CodigoHistorial = Annotated[str | None, Header(alias="X-Codigo-Historial")]


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA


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
