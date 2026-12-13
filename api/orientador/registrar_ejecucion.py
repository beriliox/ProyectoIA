"""Genera docs/registro_ejecucion.md con la evidencia de una corrida (Bloque 41).

Uso (desde api/orientador, con `docker compose up -d --build --wait`):
    python registrar_ejecucion.py

Escribe solo la zona automatica (entre AUTO:INICIO y AUTO:FIN): lo escrito fuera se conserva.
Corre los escenarios, asi que gasta cuota de Gemini.
"""

import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from buscar_secretos import con_forma_de_secreto

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"
# Lo que entra en las imagenes (ver Dockerfile y compose.yml): si cambia, el registro deja de valer
CODIGO = [".", "../../src", "../../corpus_tramites.txt"]

# Declarado a mano. Cada pieza es "real", "simulado" o "respaldo".
COMPONENTES = [
    ("Interfaz web", "real", "contenedor orientador/interfaz"),
    ("API", "real", "contenedor orientador/api (FastAPI)"),
    ("Recuperación", "real", "Chroma (indice_orientador) sobre los .txt de corpus/, embeddings de Gemini"),
    ("Modelo", "real", "gemini-3.5-flash-lite, plan gratuito"),
    ("Base de datos", "real", "PostgreSQL 16"),
    ("Consultas y datos de personas", "simulado", "24 consultas inventadas de escenarios.py"),
]

PARTE_MANUAL = """## Qué se observó

[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó

[COMPLETAR] Lo que esta ejecución no demuestra, en una o dos frases.

## Siguiente paso

[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""


def comando(*args):
    r = subprocess.run(args, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def commit_del_codigo():
    codigo, hash_corto = comando("git", "rev-parse", "--short", "HEAD")
    if codigo != 0:
        return "sin repositorio git"
    _, cambios = comando("git", "status", "--porcelain", "--", *CODIGO, f":!{REGISTRO}")
    return f"{hash_corto} ({'con cambios sin confirmar' if cambios else 'sin cambios'})"


def imagenes():
    _, texto = comando("docker", "compose", "ps", "--format", "json")
    filas = [json.loads(linea) for linea in texto.splitlines() if linea.startswith("{")]
    return ", ".join(f"{f['Image']} ({f['Health'] or f['State']})" for f in filas)


def pruebas():
    _, texto = comando(sys.executable, "-m", "pytest", "-q")
    pasan, fallan = (re.search(rf"(\d+) {palabra}", texto) for palabra in ("passed", "failed"))
    return int(pasan[1]) if pasan else 0, int(fallan[1]) if fallan else 0


def iteraciones():
    filas = [linea for linea in BITACORA.read_text(encoding="utf-8").splitlines() if re.match(r"\| \d", linea)]
    return len(filas), sum("| conservar |" in linea for linea in filas)


def zona_automatica():
    resultados = ee.correr("interfaz")  # se ejecuta ahora: no se copian cifras de una corrida anterior
    cumplidos = sum(not r["motivos"] for r in resultados)
    pasan, fallan = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    lineas = [
        "## Ejecución", "",
        "| Campo | Valor |", "|---|---|",
        f"| Fecha (UTC) | {ahora:%Y-%m-%d %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Python | {platform.python_version()} (pruebas); las imágenes usan la de su Dockerfile |",
        f"| Imágenes | {imagenes()} |",
        "| Comando | `docker compose up -d --build --wait` y `python registrar_ejecucion.py` |",
        "", "## Componentes", "",
        "| Componente | Modo | Detalle |", "|---|---|---|",
    ]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in COMPONENTES]
    lineas += [
        "", "## Resultados", "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos (por la interfaz).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan.",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas (ver docs/bitacora_ajustes.md).",
        "", "| Escenario | Categoría | Resultado |", "|---|---|---|",
    ]
    for r in resultados:
        veredicto = "; ".join(r["motivos"]).replace("|", "/") or "pasa"
        lineas.append(f"| {r['id']} | {r['categoria']} | {veredicto} |")
    return "\n".join(lineas)


def armar(zona, previo):
    if INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        despues = resto.partition(FIN)[2]
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return f"# Registro de ejecución\n\n{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"


def main():
    try:
        httpx2.get(ee.DESTINOS["interfaz"] + "/salud", timeout=5)
    except httpx2.HTTPError:
        print("La solución no responde: ejecuta docker compose up -d --wait")
        return 1
    try:
        zona = zona_automatica()
    except (ee.ModeloSinCupo, httpx2.RequestError) as error:
        print(f"No se escribió el registro: {error}")
        return 1
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else ""
    texto = armar(zona, previo)
    if con_forma_de_secreto(texto):
        print("El registro tiene forma de secreto: no se escribió.")
        return 1
    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
