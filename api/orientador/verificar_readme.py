"""Verifica que el README sea completo y que no mienta (Bloque 44): README-1 a README-8.

Uso (desde api/orientador): python verificar_readme.py
"""

import re
import subprocess
import sys
from pathlib import Path

from buscar_secretos import ASIGNACION, CLAVE_GOOGLE
from contar_friccion import normal, secciones

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
README = AQUI / "README.md"
SECCIONES = {"requisitos": "Requisitos", "instalacion": "Instalación", "configuracion": "Configuración",
             "arrancar": "Cómo arrancar", "comprobar": "Cómo comprobar", "pruebas": "Pruebas",
             "decisiones": "Decisiones", "limitaciones": "Limitaciones", "estructura": "Estructura",
             "problemas": "Problemas frecuentes"}
PUERTO_LOCAL = "8000"  # uvicorn sin Docker
GENERADAS = {".env", ".venv", "indice_gate2/"}  # se crean al usar el proyecto


def cuerpo_de(texto, clave):
    return next((cuerpo for titulo, cuerpo in secciones(texto).items() if clave in titulo), "")


def bloques(texto):
    return [linea.strip() for b in re.findall(r"```[^\n]*\n(.*?)```", texto, re.S) for linea in b.splitlines()
            if linea.strip() and not linea.strip().startswith("#")]


def candidatos(texto):
    return bloques(texto) + re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", texto, flags=re.S))


def existe(ruta):
    return (AQUI / ruta).exists() or (RAIZ / ruta).exists()


def secciones_presentes(texto):
    titulos = list(secciones(texto))
    faltan = [n for clave, n in SECCIONES.items() if not any(clave in t for t in titulos)]
    return not faltan, f"faltan las secciones: {', '.join(faltan)}" if faltan else f"{len(SECCIONES)} secciones presentes"


def variables(texto):
    plantilla = set(re.findall(r"^(?:# )?([A-Z][A-Z0-9_]*)=", (AQUI / ".env.example").read_text(encoding="utf-8"), re.M))
    leidas = set()
    for ruta in [*AQUI.glob("servicio/*.py"), *AQUI.glob("interfaz/*.py")]:
        leidas |= set(re.findall(r'(?:getenv\(|environ\.get\(|environ\[)"([A-Z0-9_]+)"', ruta.read_text(encoding="utf-8")))
    filas = {}
    for linea in cuerpo_de(texto, "configuracion").splitlines():
        if m := re.match(r"\| `([A-Z][A-Z0-9_]+)` \|", linea):
            filas[m[1]] = normal(linea)
    problemas = [f"{n} se lee en el codigo y no esta en .env.example" for n in sorted(leidas - plantilla - {"GOOGLE_API_KEY"})]
    problemas += [f"{n} no esta documentada en el README" for n in sorted((leidas | plantilla) - set(filas) - {"GOOGLE_API_KEY"})]
    problemas += [f"{n} no dice si es secreto o configuracion" for n, linea in filas.items()
                  if not re.search(r"\((secreto|configuracion)\)", linea)]
    return not problemas, "; ".join(problemas) or f"{len(filas)} variables documentadas"


def comandos_validos(texto):
    problemas, vistos = [], 0
    for c in candidatos(texto):
        if m := re.match(r"python3? +(?:-m +([\w.]+)|(\S+\.py))", c):
            vistos += 1
            modulo, archivo = m[1], m[2]
            if modulo and modulo not in ("pytest", "venv") and not existe(modulo.replace(".", "/") + ".py"):
                problemas.append(f"modulo desconocido: {c}")
            if archivo and not existe(archivo):
                problemas.append(f"no existe {archivo}")
        if m := re.match(r"(?:cp|pip install -r) +(\S+)", c):
            vistos += 1
            if not existe(m[1]):
                problemas.append(f"no existe {m[1]}")
    if not vistos:
        return False, "el README no trae ningun comando que ejecutar"
    return not problemas, "; ".join(sorted(set(problemas))) or f"{vistos} comandos apuntan a archivos que existen"


def rutas_validas(texto):
    problemas, vistas = [], set()
    for c in re.findall(r"`([^`\s]+)`", re.sub(r"```.*?```", "", texto, flags=re.S)):
        if c.startswith(("/", "http")) or c in GENERADAS or re.search(r'[{}*<>="\\]', c):
            continue
        if "/" in c or c.endswith((".py", ".md", ".yml", ".txt")):
            if c.startswith("logs/"):  # carpeta que se genera al usar el servicio
                continue
            vistas.add(c)
            if not existe(c.rstrip("/")):
                problemas.append(f"no existe {c}")
    if not vistas:
        return False, "el README no cita ningun archivo del proyecto"
    return not problemas, "; ".join(sorted(problemas)) or f"{len(vistas)} rutas citadas, todas existen"


def puertos(texto):
    reales = set(re.findall(r'"(?:127\.0\.0\.1:)?(\d+):\d+"', (AQUI / "compose.yml").read_text(encoding="utf-8")))
    citados = set(re.findall(r"127\.0\.0\.1:(\d+)", texto))
    problemas = [f"el puerto {p} de compose.yml no esta" for p in sorted(reales) if p not in texto]
    problemas += [f"el README usa {p} y compose.yml no" for p in sorted(citados - reales - {PUERTO_LOCAL})]
    return not problemas, "; ".join(problemas) or f"puertos del README: {', '.join(sorted(reales))}"


def sin_secretos(texto):
    malas = [f"linea {n}" for n, linea in enumerate(texto.splitlines(), 1) if CLAVE_GOOGLE.search(linea) or ASIGNACION.search(linea)]
    return not malas, f"posible secreto en {', '.join(malas)}" if malas else "ninguna clave ni valor de secreto"


def version_de_python(texto):
    imagen = re.search(r"FROM python:(\d+\.\d+)", (AQUI / "Dockerfile").read_text(encoding="utf-8"))[1]
    citadas = re.findall(r"Python (\d+\.\d+)", texto)
    return imagen in citadas, f"imagen {imagen}; el README dice {', '.join(citadas) or 'ninguna'}"


def pruebas_ejecutan(texto):
    if "python -m pytest -q api/orientador/tests" not in texto:
        return False, "el README no dice como ejecutar las pruebas"
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "api/orientador/tests"], cwd=RAIZ,
                       capture_output=True, text=True)
    ultima = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    return r.returncode == 0, "el comando de pruebas del README termina bien" if r.returncode == 0 else f"pytest: {ultima}"


def main():
    texto = README.read_text(encoding="utf-8")
    reglas = [("secciones", secciones_presentes), ("variables", variables), ("comandos", comandos_validos),
              ("rutas", rutas_validas), ("puertos", puertos), ("secretos", sin_secretos),
              ("version de Python", version_de_python), ("pruebas", pruebas_ejecutan)]
    cumplidas = 0
    for n, (nombre, regla) in enumerate(reglas, 1):
        ok, evidencia = regla(texto)
        cumplidas += ok
        print(f"{'PASA ' if ok else 'FALLA'} README-{n} {nombre} -> {evidencia}")
    print(f"\n{cumplidas} de {len(reglas)} comprobaciones cumplidas")
    return 0 if cumplidas == len(reglas) else 1


if __name__ == "__main__":
    sys.exit(main())
