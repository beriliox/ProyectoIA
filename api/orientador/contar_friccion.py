"""Cuenta las fricciones del diario por seccion del README (Bloque 44).

Uso (desde api/orientador): python contar_friccion.py [--readme README.md]
"""

import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

DIARIO = Path("docs/diario_de_friccion.md")


def normal(texto):
    base = unicodedata.normalize("NFKD", texto).casefold()
    return "".join(c for c in base if not unicodedata.combining(c))


def secciones(texto):
    """{titulo normalizado: cuerpo}. No confunde con titulos los comentarios "#" de los bloques de codigo."""
    resultado, titulo, en_bloque = {}, None, False
    for linea in texto.splitlines():
        if linea.startswith("```"):
            en_bloque = not en_bloque
        m = None if en_bloque else re.match(r"#{1,3} +(.+)", linea)
        if m:
            titulo = normal(m[1])
            resultado[titulo] = ""
        elif titulo:
            resultado[titulo] += linea + "\n"
    return resultado


def leer_diario(ruta=DIARIO):
    filas = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.strip("|").split("|")]
        if len(celdas) == 4 and celdas[0].isdigit():
            filas.append(celdas[3])
    return filas


def falta_en(readme, seccion):
    partes = secciones(readme.read_text(encoding="utf-8"))
    if normal(seccion) == "descripcion":  # no lleva titulo propio: es el texto bajo el titulo principal
        return len([x for x in next(iter(partes.values()), "").splitlines() if x.strip()]) < 3
    return not any(normal(seccion) in t for t in partes)


def main(argumentos):
    filas = leer_diario()
    cuentas = Counter(filas)
    for seccion, n in sorted(cuentas.items(), key=lambda x: (-x[1], x[0])):
        print(f"{seccion:<22}{n}")
    print(f"\n{len(filas)} fricciones en {len(cuentas)} secciones")
    if "--readme" not in argumentos:
        return 0
    readme = Path(argumentos[argumentos.index("--readme") + 1])
    faltan = [s for s in cuentas if falta_en(readme, s)]
    for s in faltan:
        print(f"FALTA la seccion {s}")
    if not faltan:
        print(f"{readme} tiene las {len(cuentas)} secciones del diario")
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
