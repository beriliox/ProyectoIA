"""Genera docs/api.md ejecutando cada ejemplo contra la aplicacion (Bloque 45). Sin red, clave ni cuota.

Uso (desde api/orientador):
    python generar_api_md.py              # escribe docs/api.md
    python generar_api_md.py --comprobar  # falla si no esta al dia
"""

import contextlib
import json
import logging
import re
import sys
import tempfile
from pathlib import Path

from dobles import TRAMOS, IndiceFalso, ModeloFalso  # agrega la raiz del repositorio al path
from ejemplos_api import CODIGO, EJEMPLOS

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.orientador.servicio import bd, logica, trazas
from api.orientador.servicio.historial import Base
from api.orientador.servicio.main import app
from api.orientador.servicio.rag_orientador import ModeloNoDisponible

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "docs" / "api.md"
BASE = "http://127.0.0.1:8001"
RESPUESTA = "El tramo B llega hasta $553.553 [1]."


def falla(excepcion):
    def responder(pregunta, turnos=None):
        raise excepcion

    return responder


@contextlib.contextmanager
def servicio():
    """La aplicacion real con modelo e indice de mentira y una base temporal. Al salir restaura todo."""
    recursos, responder = dict(logica._recursos_cargados), logica.responder
    archivo, log = trazas.ARCHIVO, logging.getLogger("orientador")
    nivel = log.level
    with tempfile.TemporaryDirectory() as tmp:
        motor = create_engine(f"sqlite:///{tmp}/h.db")
        vacio = create_engine(f"sqlite:///{tmp}/vacia.db")  # sin tablas: simula la base caida
        Base.metadata.create_all(motor)
        actual = {"motor": motor}

        def sesion():
            with Session(actual["motor"]) as s:
                yield s

        def preparar(escenario):
            actual["motor"] = vacio if escenario == "sin_base" else motor
            logica.responder = {"saturado": falla(ModeloNoDisponible("saturado")),
                                "sin_respuesta": falla(ModeloNoDisponible("sin_respuesta")),
                                "falla": falla(RuntimeError("x"))}.get(escenario, responder)
            logica._recursos_cargados.update(
                indice=IndiceFalso() if escenario == "sin_fragmentos" else IndiceFalso(TRAMOS),
                modelo=ModeloFalso(RESPUESTA))

        trazas.ARCHIVO = Path(tmp) / "trazas.jsonl"
        log.setLevel(logging.CRITICAL)  # los errores provocados no ensucian la salida
        app.dependency_overrides[bd.abrir_sesion] = sesion
        try:
            yield TestClient(app, raise_server_exceptions=False), preparar
        finally:
            app.dependency_overrides.clear()
            logica.responder, trazas.ARCHIVO = responder, archivo
            log.setLevel(nivel)
            logica._recursos_cargados.clear()
            logica._recursos_cargados.update(recursos)
            motor.dispose()
            vacio.dispose()


def estable(cuerpo, codigo):
    """Cambia por un valor fijo lo que varia en cada ejecucion."""
    texto = json.dumps(cuerpo, ensure_ascii=False, indent=2)
    texto = re.sub(r"trace-[0-9a-f]{8}", "trace-00000000", texto)
    texto = re.sub(r'("creada_en": )"[^"]*"', r'\1"2026-01-01T00:00:00+00:00"', texto)
    return texto.replace(codigo, "AAAA-BBBB-CCCC") if codigo else texto


def cabeceras_de(ej, codigo):
    return {n: v.replace(CODIGO, codigo) for n, v in ej.get("cabeceras", {}).items()}


def como_curl(ej):
    partes = [f"curl -s -X {ej['metodo']} {BASE}{ej['ruta']}"]
    partes += [f'-H "{n}: {v}"' for n, v in cabeceras_de(ej, "AAAA-BBBB-CCCC").items()]
    if "json" in ej:
        partes += ['-H "Content-Type: application/json"', f"-d '{json.dumps(ej['json'], ensure_ascii=False)}'"]
    return " \\\n  ".join(partes)


def como_python(ej):
    """El mismo ejemplo en una linea, para PowerShell."""
    extra = f", headers={cabeceras_de(ej, 'AAAA-BBBB-CCCC')!r}" if "cabeceras" in ej else ""
    extra += f", json={ej['json']!r}" if "json" in ej else ""
    return (f'python -c "import httpx; r = httpx.request({ej["metodo"]!r}, {BASE + ej["ruta"]!r}{extra}, timeout=60); '
            'print(r.status_code, r.json())"')


def regla(e):
    """Las restricciones del contrato en una frase."""
    e = next((x for x in e.get("anyOf", []) if x.get("type") != "null"), e)
    partes = []
    if "minLength" in e or "maxLength" in e:
        partes.append(f"{e.get('minLength', 0)} a {e.get('maxLength')} caracteres")
    if "pattern" in e:
        partes.append(f"formato `{e['pattern']}`".replace("|", "\\|"))
    if e.get("type") == "boolean":
        partes.append("`true` o `false`")
    return ", ".join(partes) or "sin restricción"


def campos_de(spec, ref):
    return spec["components"]["schemas"][ref["$ref"].rsplit("/", 1)[1]]["properties"]


def tabla(titulo, encabezados, filas):
    return [f"**{titulo}**", "", "| " + " | ".join(encabezados) + " |", "|" + "---|" * len(encabezados),
            *("| " + " | ".join(f) + " |" for f in filas), ""]


def seccion_operacion(spec, metodo, ruta, op, resultados):
    lineas = [f"## {metodo.upper()} {ruta}", "", op["summary"] + ".", ""]
    if op.get("description"):
        lineas += [" ".join(op["description"].split()), ""]
    if op.get("parameters"):
        lineas += tabla("Parámetros", ["Nombre", "Dónde va", "¿Obligatorio?", "Regla"],
                        [[f"`{p['name']}`", {"header": "cabecera", "path": "ruta"}.get(p["in"], p["in"]),
                          "sí" if p.get("required") else "no", regla(p["schema"])] for p in op["parameters"]])
    if "requestBody" in op:
        campos = campos_de(spec, op["requestBody"]["content"]["application/json"]["schema"])
        lineas += tabla("Cuerpo (JSON)", ["Campo", "Regla", "Descripción"],
                        [[f"`{n}`", regla(e), e.get("description", "")] for n, e in campos.items()])
    lineas += tabla("Respuestas", ["Estado", "Significado"],
                    [[c, "Respuesta correcta." if c.startswith("2") else r["description"]]
                     for c, r in op["responses"].items()])
    correcta = next(r for c, r in op["responses"].items() if c.startswith("2"))
    esquema = correcta["content"]["application/json"]["schema"]
    if "$ref" in esquema:
        lineas += tabla("Campos de la respuesta correcta", ["Campo", "Significado"],
                        [[f"`{n}`", e.get("description", "")] for n, e in campos_de(spec, esquema).items()])
    lineas += ["**Ejemplos**", ""]
    for ej, estado, texto in resultados:
        if (ej["metodo"], ej["en"]) == (metodo.upper(), ruta):
            lineas += [f"### {ej['id']}. {ej['titulo']}", "", "```bash", como_curl(ej), "```", "",
                       "En Windows PowerShell, o si prefieres Python:", "", "```bash", como_python(ej), "```", "",
                       f"Respuesta: estado **{estado}**.", "", "```json", texto, "```", ""]
    return lineas


def sin_ejemplos(spec, ejemplos=EJEMPLOS):
    cubiertas = {(e["metodo"], e["en"]) for e in ejemplos}
    return [f"{m.upper()} {r}" for r, ops in spec["paths"].items() for m in ops if (m.upper(), r) not in cubiertas]


def documento():
    spec = app.openapi()
    resultados = []
    with servicio() as (cliente, preparar):
        preparar(None)
        codigo = cliente.post("/historiales", json={"alias": "Luna", "consentimiento": True}).json()["codigo"]
        cliente.post("/consultas", json=EJEMPLOS[1]["json"], headers={"X-Codigo-Historial": codigo})
        for ej in EJEMPLOS:  # en orden: se ve el historial antes de borrarlo
            preparar(ej.get("escenario"))
            r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"), headers=cabeceras_de(ej, codigo))
            cuerpo = r.json()
            nuevo = cuerpo.get("codigo") if r.status_code == 201 else None
            resultados.append((ej, r.status_code, estable(cuerpo, nuevo or codigo)))
    lineas = ["# Referencia de la API", "",
              "Generado por `generar_api_md.py`: no se edita a mano. Cada respuesta es la que devolvió el servicio.", "",
              f"Dirección base: {BASE} (con Docker Compose). Sin Docker, usa el puerto 8000.", "",
              "Para que el documento no cambie en cada ejecución, los ejemplos usan un **modelo y un índice de "
              "mentira**: la forma de la respuesta es la real, la redacción no. El `trace_id`, el código del historial y "
              "las fechas se muestran con un valor fijo. Para los ejemplos con `AAAA-BBBB-CCCC`, usa el código que "
              "recibiste al crear tu historial.", ""]
    for ruta, ops in spec["paths"].items():
        for metodo, op in ops.items():
            lineas += seccion_operacion(spec, metodo, ruta, op, resultados)
    errores = spec["components"]["schemas"]["ErrorRespuesta"]["properties"]
    lineas += ["## Formato de los errores", ""]
    lineas += tabla("Todos los errores tienen la misma forma", ["Campo", "Significado"],
                    [[f"`{n}`", e.get("description", "")] for n, e in errores.items()])
    return "\n".join(lineas)


def main(argumentos):
    faltan = sin_ejemplos(app.openapi())
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    texto = documento()
    if "--comprobar" in argumentos:
        if not SALIDA.exists() or SALIDA.read_text(encoding="utf-8") != texto:
            print("docs/api.md está desactualizado: ejecuta python generar_api_md.py")
            return 1
        print("docs/api.md está al día con el servicio")
        return 0
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escrito docs/api.md: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
