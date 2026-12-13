"""Sigue el README sobre un clon limpio (Bloque 44): FRIO-1 a FRIO-5.

Uso (desde api/orientador, con todo guardado en git): python probar_en_frio.py
Solo lo que esta en un commit llega al clon. No usa Docker ni clave; descarga las dependencias.
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from verificar_readme import RAIZ, bloques, cuerpo_de

PUERTO = 8000
README = Path("api/orientador/README.md")


def ejecutar(orden, carpeta, entorno):
    r = subprocess.run(orden, shell=True, cwd=carpeta, env=entorno, capture_output=True, text=True, errors="replace")
    salida = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    return r.returncode, (salida[-1][:110] if salida else "")


def pedir(ruta):
    with urllib.request.urlopen(f"http://127.0.0.1:{PUERTO}{ruta}", timeout=5) as r:
        return json.load(r)


def esperar_salud():
    for _ in range(60):
        try:
            return pedir("/salud")
        except OSError:
            time.sleep(0.5)


def puerto_libre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PUERTO)) != 0


def recorrido(paso):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        clon = Path(tmp) / "proyecto"
        r = subprocess.run(["git", "clone", "--quiet", str(RAIZ), str(clon)], capture_output=True, text=True)
        archivos = subprocess.run(["git", "ls-files"], cwd=clon, capture_output=True, text=True).stdout.split()
        if not paso("clon limpio", r.returncode == 0 and bool(archivos), f"{len(archivos)} archivos llegan desde git"):
            return
        texto = (clon / README).read_text(encoding="utf-8")
        entorno = dict(os.environ)
        for nombre in ("PYTHONPATH", "VIRTUAL_ENV", "API_KEY", "GOOGLE_API_KEY"):
            entorno.pop(nombre, None)
        entorno["PATH"] = f"{clon / '.venv' / 'bin'}{os.pathsep}{entorno['PATH']}"
        entorno["PIP_NO_CACHE_DIR"] = "1"
        ordenes = [x for x in bloques(cuerpo_de(texto, "instalacion")) if not x.startswith("source")]
        fallo = None
        for orden in ordenes:
            codigo, ultima = ejecutar(orden, clon, entorno)
            if codigo != 0:
                fallo = f"{orden!r} termina con {codigo}: {ultima}"
                break
        if not paso("instalacion", bool(ordenes) and not fallo,
                    fallo or f"{len(ordenes)} comandos del README terminaron bien"):
            return
        prueba = next((x for x in bloques(cuerpo_de(texto, "pruebas")) if "pytest" in x), "false")
        codigo, ultima = ejecutar(prueba, clon, entorno)
        paso("pruebas", codigo == 0, ultima)
        arranque = next((x for x in bloques(cuerpo_de(texto, "arrancar")) if x.startswith("uvicorn")), None)
        if not arranque or not puerto_libre():
            paso("arranque", False, "el README no dice como arrancar sin Docker" if not arranque
                 else f"el puerto {PUERTO} esta ocupado")
            return
        servidor = subprocess.Popen("exec " + arranque, shell=True, cwd=clon, env=entorno,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            salud = esperar_salud()
            if paso("arranque", bool(salud), f"/salud responde {salud}" if salud else "no respondio en 30 segundos"):
                seccion = pedir("/secciones/sec_12")
                paso("consulta", "Pensión Garantizada Universal" in seccion["texto"], seccion["fuente"][:80])
        finally:
            servidor.terminate()
            servidor.wait()


def main():
    resultados = []

    def paso(nombre, ok, evidencia):
        resultados.append(ok)
        print(f"{'PASA ' if ok else 'FALLA'} FRIO-{len(resultados)} {nombre} -> {evidencia}", flush=True)
        return ok

    recorrido(paso)
    print(f"\n{sum(resultados)} de {len(resultados)} pasos cumplidos")
    return 0 if all(resultados) and len(resultados) == 5 else 1


if __name__ == "__main__":
    sys.exit(main())
