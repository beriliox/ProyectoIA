"""Verifica la ejecucion de extremo a extremo y su bitacora (Bloque 40).

Uso (desde api/orientador, con `docker compose up -d --wait`):
    python verificar_ejecucion.py
EJE-4 y EJE-5 llaman al modelo (tres corridas de escenarios): gastan cuota de Gemini.
"""

import re
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from escenarios import ESCENARIOS

BITACORA = Path("docs/bitacora_ajustes.md")
COLUMNAS = ["Iteración", "Qué falló", "Palanca", "Cambio", "Antes", "Después", "Decisión"]
MINIMO_ESCENARIOS, MINIMO_CATEGORIAS, MINIMO_ITERACIONES = 10, 4, 2
OBLIGATORIAS = ("fuera de alcance", "error esperado", "control")
CIFRA = re.compile(r"(\d+) de (\d+)")


def escenarios_completos():
    ids = [e["id"] for e in ESCENARIOS]
    categorias = {e["categoria"] for e in ESCENARIOS}
    problemas = []
    if len(ESCENARIOS) < MINIMO_ESCENARIOS:
        problemas.append(f"hay {len(ESCENARIOS)} escenarios y se piden {MINIMO_ESCENARIOS}")
    if len(set(ids)) != len(ids):
        problemas.append("hay identificadores repetidos")
    if len(categorias) < MINIMO_CATEGORIAS:
        problemas.append(f"hay {len(categorias)} categorias y se piden {MINIMO_CATEGORIAS}")
    if faltan := [c for c in OBLIGATORIAS if c not in categorias]:
        problemas.append(f"faltan las categorias {faltan}")
    return not problemas, "; ".join(problemas) or f"{len(ids)} escenarios en {len(categorias)} categorias"


def filas_de_la_bitacora():
    filas = []
    for linea in BITACORA.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if celdas[0] != "Iteración" and not set(celdas[0]) <= set("-: ") and len(celdas) == len(COLUMNAS):
            filas.append(dict(zip(COLUMNAS, celdas)))
    return filas


def bitacora_completa():
    filas = filas_de_la_bitacora()
    if len(filas) < MINIMO_ITERACIONES:
        return False, f"hay {len(filas)} iteracion(es) y se piden {MINIMO_ITERACIONES}"
    problemas, mejoras = [], 0
    for f in filas:
        antes, despues = CIFRA.search(f["Antes"]), CIFRA.search(f["Después"])
        decision = f["Decisión"].lower()
        if not all(f.values()):
            problemas.append(f"iteracion {f['Iteración']}: hay columnas vacias")
        elif not (antes and despues):
            problemas.append(f'iteracion {f["Iteración"]}: Antes y Después se escriben como "9 de 12"')
        elif decision not in ("conservar", "descartar"):
            problemas.append(f"iteracion {f['Iteración']}: Decisión debe ser conservar o descartar")
        elif decision == "conservar" and int(despues[1]) > int(antes[1]):
            mejoras += 1
    if not problemas and not mejoras:
        problemas.append("ninguna iteracion conservada mejoro el resultado")
    return not problemas, "; ".join(problemas) or f"{len(filas)} iteraciones, {mejoras} con mejora conservada"


def solucion_responde():
    problemas = []
    for nombre, base in ee.DESTINOS.items():
        try:
            r = httpx2.get(base + "/salud", timeout=5)
            if r.status_code != 200:
                problemas.append(f"{nombre}: estado {r.status_code}")
        except httpx2.HTTPError:
            problemas.append(f"{nombre}: no responde (docker compose up -d)")
    return not problemas, "; ".join(problemas) or "la interfaz y la API responden en /salud"


def escenarios_cumplen():
    resultados = ee.correr()
    fallan = [r["id"] for r in resultados if r["motivos"]]
    cifra = f"{len(resultados) - len(fallan)} de {len(resultados)}"
    return not fallan, f"{cifra}; fallan {fallan}" if fallan else f"{cifra} escenarios cumplidos"


def repetible_y_coherente():
    primera, segunda = ee.correr(), ee.correr()
    if ee.firma(primera) != ee.firma(segunda):
        return False, "dos corridas dieron resultados distintos"
    real = (sum(not r["motivos"] for r in primera), len(primera))
    conservadas = [f for f in filas_de_la_bitacora() if f["Decisión"].lower() == "conservar"]
    anotada = CIFRA.search(conservadas[-1]["Después"]) if conservadas else None
    if not anotada:
        return False, "la bitácora no tiene una iteración conservada"
    if (int(anotada[1]), int(anotada[2])) != real:
        return False, f"la bitácora dice {anotada[0]} y la corrida da {real[0]} de {real[1]}"
    return True, f"dos corridas iguales; {real[0]} de {real[1]} como en la bitácora"


COMPROBACIONES = [
    ("EJE-1", "escenarios completos", escenarios_completos),
    ("EJE-2", "bitácora de ajustes", bitacora_completa),
    ("EJE-3", "la solución responde", solucion_responde),
    ("EJE-4", "los escenarios se cumplen", escenarios_cumplen),
    ("EJE-5", "repetible y coherente con la bitácora", repetible_y_coherente),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {error}"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += ok
        if id_ == "EJE-3" and not ok:
            break
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} comprobaciones cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
