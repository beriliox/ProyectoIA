"""Comprueba la cobertura de la tabla y guarda el resultado real de las peticiones."""

import json
import sys
from datetime import date
from pathlib import Path

import httpx2

from .casos import CASOS, ejecutar_caso
from .cliente_externo import BASE_URL

RUTA = Path(__file__).resolve().parent / "docs" / "registro_pruebas.md"


def verificar_cobertura(casos):
    validos = [c for c in casos if c["id"].startswith("V-")]
    invalidos = [c for c in casos if c["id"].startswith("I-")]
    errores = []
    if len(validos) < 3:
        errores.append(f"Hay {len(validos)} casos validos y se piden al menos 3.")
    if len(invalidos) < 5:
        errores.append(f"Hay {len(invalidos)} casos invalidos y se piden al menos 5.")
    for estado in sorted({404, 405, 422} - {c["estado"] for c in invalidos}):
        errores.append(f"Ningun caso invalido espera el estado {estado}.")
    return errores


def describir(caso):
    cuerpo = caso.get("contenido")
    if "json" in caso:
        cuerpo = json.dumps(caso["json"], ensure_ascii=False)
    peticion = f"{caso['metodo']} {caso['ruta']}"
    if cuerpo is not None:
        peticion += " " + (cuerpo if len(cuerpo) <= 90 else cuerpo[:87] + "...")
    return peticion


def registrar(base_url):
    filas, cumplidos = [], 0
    for caso in CASOS:
        with httpx2.Client(base_url=base_url, timeout=60) as cliente:  # una conexion por caso
            ok, estado, _ = ejecutar_caso(cliente, caso)
        cumplidos += int(ok)
        filas.append((caso["id"], caso["descripcion"], describir(caso),
                      caso["estado"], estado, "PASA" if ok else "FALLA"))
    lineas = [
        "# Registro de pruebas de la API",
        "",
        f"- Fecha: {date.today().isoformat()}",
        f"- Servicio probado: {base_url} (cliente HTTP: httpx2)",
        f"- Resultado: {cumplidos} de {len(filas)} casos cumplidos",
        "",
        "| Caso | Descripcion | Peticion | Esperado | Obtenido | Resultado |",
        "|---|---|---|---:|---:|---|",
    ]
    lineas += ["| " + " | ".join(str(c).replace("|", r"\|") for c in fila) + " |" for fila in filas]
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    RUTA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return cumplidos, len(filas)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else BASE_URL
    errores = verificar_cobertura(CASOS)
    if errores:
        sys.exit("\n".join(f"ERROR: {e}" for e in errores))
    try:
        cumplidos, total = registrar(base)
    except httpx2.RequestError as exc:
        sys.exit(f"No se pudo conectar a {base} ({type(exc).__name__}). Arranca el servicio.")
    print(f"Registro escrito en {RUTA.name}: {cumplidos} de {total} casos")
    sys.exit(0 if cumplidos == total else 1)
