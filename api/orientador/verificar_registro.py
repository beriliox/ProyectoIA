"""Verifica docs/registro_ejecucion.md (Bloque 41): REG-1 a REG-6.

Uso (desde api/orientador): python verificar_registro.py
No necesita la composicion levantada ni llama al modelo.
"""

import re
import subprocess
import sys

from buscar_secretos import con_forma_de_secreto
from escenarios import ESCENARIOS
from registrar_ejecucion import CODIGO, FIN, INICIO, REGISTRO

SECCIONES = ["Qué se observó", "Qué no se probó", "Siguiente paso"]
MINIMO_CARACTERES = 40
COMMIT = re.compile(r"\| Commit del código \| ([0-9a-f]{7,40}) \(([^)]*)\) \|")
CIFRA = re.compile(r"Escenarios: (\d+) de (\d+) cumplidos")
FILA = re.compile(r"^\| (E-\d+) \| [^|]+ \| ([^|]+) \|$", re.M)
PRUEBAS = re.compile(r"Pruebas automáticas: (\d+) pasan, (\d+) fallan")


def seccion(texto, titulo):
    m = re.search(rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
    return m[1].strip() if m else None


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def estructura(texto):
    if INICIO not in texto or FIN not in texto:
        return False, "faltan las marcas AUTO:INICIO / AUTO:FIN"
    if faltan := [s for s in SECCIONES if seccion(texto, s) is None]:
        return False, f"faltan las secciones {faltan}"
    return True, "zona automática y tres secciones manuales"


def manual_completo(texto):
    problemas = []
    for titulo in SECCIONES:
        cuerpo = seccion(texto, titulo) or ""
        if "[COMPLETAR]" in cuerpo:
            problemas.append(f"'{titulo}' sigue sin completar")
        elif len(cuerpo) < MINIMO_CARACTERES:
            problemas.append(f"'{titulo}' es demasiado breve")
    return not problemas, "; ".join(problemas) or "las tres secciones están escritas"


def commit_vigente(texto):
    m = COMMIT.search(texto)
    if not m:
        return False, "el registro no trae un commit del código"
    hash_, estado = m.groups()
    if estado != "sin cambios":
        return False, f"se ejecutó {estado}"
    if git("cat-file", "-e", f"{hash_}^{{commit}}")[0] != 0:
        return False, f"el commit {hash_} no existe en este repositorio"
    cambios = git("diff", "--name-only", hash_, "HEAD", "--", *CODIGO)[1].splitlines()
    if de_codigo := [f for f in cambios if not f.startswith("api/orientador/docs/")]:
        return False, f"el código cambió después de {hash_}: {de_codigo[:3]}"
    return True, f"{hash_} sigue siendo el código actual"


def cifras_coherentes(texto):
    m, p = CIFRA.search(texto), PRUEBAS.search(texto)
    if not (m and p):
        return False, "faltan las cifras de escenarios o de pruebas"
    cumplidos, total = int(m[1]), int(m[2])
    filas = FILA.findall(texto)
    pasan = sum(r.strip() == "pasa" for _, r in filas)
    problemas = []
    if total != len(ESCENARIOS):
        problemas.append(f"dice {total} escenarios y escenarios.py tiene {len(ESCENARIOS)}")
    if (len(filas), pasan) != (total, cumplidos):
        problemas.append(f"la tabla suma {pasan} de {len(filas)}, la cifra dice {cumplidos} de {total}")
    if int(p[2]) != 0:
        problemas.append(f"hay {p[2]} pruebas que fallan")
    return not problemas, "; ".join(problemas) or f"{cumplidos} de {total}; {p[1]} pruebas pasan"


def respaldos_declarados(texto):
    respaldos = re.findall(r"\| ([^|\n]+) \| respaldo \|", texto)
    if not respaldos:
        return True, "no se usó ningún respaldo"
    limites = (seccion(texto, "Qué no se probó") or "").lower()
    faltan = [p for p in [*(r.strip().lower() for r in respaldos), "respaldo"] if p not in limites]
    return not faltan, f"'Qué no se probó' no nombra {faltan}" if faltan else "respaldo declarado en el registro"


def sin_secretos(texto):
    if con_forma_de_secreto(texto):
        return False, "el registro tiene forma de secreto"
    if git("ls-files", ".env", "../../.env")[1]:
        return False, ".env está en el repositorio"
    return True, "ningún valor con forma de secreto"


COMPROBACIONES = [
    ("REG-1", "estructura del registro", estructura),
    ("REG-2", "secciones manuales escritas", manual_completo),
    ("REG-3", "commit vigente", commit_vigente),
    ("REG-4", "cifras coherentes con la tabla", cifras_coherentes),
    ("REG-5", "respaldos declarados", respaldos_declarados),
    ("REG-6", "sin secretos", sin_secretos),
]


def ejecutar():
    if not REGISTRO.exists():
        print(f"FALLA REG-1 no existe {REGISTRO}")
        return False
    texto = REGISTRO.read_text(encoding="utf-8")
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba(texto)
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += ok
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} comprobaciones cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
