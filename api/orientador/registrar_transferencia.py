"""Escribe docs/prueba_transferencia.md desde transferencia.py (Bloque 45).

Uso (desde api/orientador): python registrar_transferencia.py [--escribir]
"""

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import transferencia as t

REGISTRO = Path(__file__).resolve().parent / "docs" / "prueba_transferencia.md"


def huella():
    datos = [t.LECTOR, t.PASADAS, t.OBSERVACIONES]
    return hashlib.sha256(json.dumps(datos, sort_keys=True).encode()).hexdigest()[:12]


def cumple(p):
    return (p["llego_a_respuesta"] and p["minutos"] <= t.META["minutos"]
            and p["preguntas_al_autor"] <= t.META["preguntas"])


def documento():
    lineas = ["# Prueba de transferencia", "", f"Fecha: {date.today().isoformat()}",
              f"Lector: {t.LECTOR or 'pendiente: todavía no se ha hecho la prueba'}",
              f"Meta: primera respuesta en {t.META['minutos']} minutos o menos y sin preguntas.",
              f"Huella del registro: {huella()}", "", "## Pasadas", "",
              "| Pasada | Minutos | Preguntas al autor | Resultado |", "|---|---|---|---|"]
    lineas += [f"| {p['numero']} | {p['minutos']} | {p['preguntas_al_autor']} | "
               f"{'cumple' if cumple(p) else 'no cumple'} |" for p in t.PASADAS]
    lineas += ["", "## Observaciones", "", "| ID | Pasada | Momento | Qué pasó | Causa | Arreglo | Estado |",
               "|---|---|---|---|---|---|---|"]
    lineas += [f"| {o['id']} | {o['pasada']} | {o['momento']} | {o['que_paso']} | {o['causa']} | {o['arreglo']} "
               f"| {o['estado']} |" for o in t.OBSERVACIONES]
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    for p in t.PASADAS:
        print(f"pasada {p['numero']}: {p['minutos']} min, {p['preguntas_al_autor']} preguntas, "
              f"{'cumple la meta' if cumple(p) else 'no cumple'}")
    print(f"{len(t.PASADAS)} pasadas y {len(t.OBSERVACIONES)} observaciones")
    if "--escribir" in sys.argv:
        REGISTRO.write_text(documento(), encoding="utf-8")
        print("registro escrito en docs/prueba_transferencia.md")
