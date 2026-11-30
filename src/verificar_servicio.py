# Comprueba el servicio contra la documentacion y los criterios CA-01 a CA-04 de la ficha.
# Los criterios CA hacen consultas reales: necesitan la clave en .env y el indice creado.
import re
import sys
from functools import cache
from pathlib import Path

from fastapi.testclient import TestClient

# servicio/ esta en la raiz del repositorio y este archivo en src/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from servicio.main import app

cliente = TestClient(app, raise_server_exceptions=False)
PGU = "¿Qué edad y residencia exige la PGU?"
SIN_INFORMACION = ("no tengo", "no cuento", "no hay", "no se ", "no contiene", "no incluye", "no alcanza", "no dispongo")


@cache  # una sola llamada por pregunta
def consultar(pregunta):
    r = cliente.post("/consultas", json={"pregunta": pregunta})
    if r.status_code != 200:
        raise RuntimeError(f"estado {r.status_code}")
    return r.json()


def esquema():
    return cliente.get("/openapi.json").json()


def docs_navegables():
    r = cliente.get("/docs")
    if r.status_code != 200:
        return False, f"/docs responde {r.status_code}"
    return True, f"rutas documentadas: {sorted(esquema()['paths'])}"


def campos_documentados():
    esquemas = esquema()["components"]["schemas"]
    sin = [f"{n}.{c}" for n in ("Consulta", "Respuesta")
           for c, datos in esquemas[n]["properties"].items() if "description" not in datos]
    return (False, f"sin descripcion: {sin}") if sin else (True, "todos los campos tienen descripcion")


def ca_01():
    datos = consultar(PGU)
    return set(datos) == {"respuesta", "fuentes", "trace_id"}, f"campos: {sorted(datos)}"


def ca_02():
    datos = consultar(PGU)
    ok = bool(re.search(r"\[\d", datos["respuesta"])) and any(
        "Pensión Garantizada Universal" in f and "https://www.spensiones.cl" in f for f in datos["fuentes"])
    return ok, f"fuentes: {len(datos['fuentes'])} -> {datos['fuentes'][:1]}"


def ca_03():
    datos = consultar("¿Cómo saco el pasaporte?")
    texto = datos["respuesta"].lower()
    ok = datos["fuentes"] == [] and any(frase in texto for frase in SIN_INFORMACION)
    return ok, f"fuentes: {datos['fuentes']} | {datos['respuesta'][:110]!r}"


def ca_04():
    datos = consultar("¿Tengo derecho al Subsidio Único Familiar?")
    texto = datos["respuesta"].lower()
    afirma = re.search(r"(?<!si )(?<!que )(sí |no )?tienes derecho", texto)
    return "municipalidad" in texto and not afirma, f"municipalidad: {'municipalidad' in texto}, afirma derecho: {bool(afirma)}"


COMPROBACIONES = [
    ("DOC-1", "documentacion en /docs", docs_navegables),
    ("DOC-2", "campos documentados", campos_documentados),
    ("CA-01", "JSON con respuesta, fuentes y trace_id", ca_01),
    ("CA-02", "cita numerada, seccion de la PGU y URL", ca_02),
    ("CA-03", "pasaporte: no inventa ni cita fuentes", ca_03),
    ("CA-04", "beneficio: dice donde confirmar y no afirma derecho", ca_04),
]


def ejecutar(comprobaciones):
    cumplidas = 0
    for id_, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {type(error).__name__}({error})"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return cumplidas == len(comprobaciones)


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)
