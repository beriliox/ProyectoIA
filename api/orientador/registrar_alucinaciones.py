"""Registra que sondas de alucinacion detecta el servicio (Bloque 43).

Uso: python registrar_alucinaciones.py [--escribir]. Sale con 1 si una escapa sin decision escrita.
"""

import sys
from datetime import date
from pathlib import Path

from dobles import TRAMOS  # noqa: F401  (deja api.orientador importable)

from alucinaciones import SONDAS
from api.orientador.servicio.fundamentacion import problemas_de_respaldo

REGISTRO = Path("docs/registro_alucinaciones.md")


def evaluar(sonda):
    apoyo = [f"{d.metadata['fuente']} {d.page_content}" for d in sonda["fragmentos"]]
    if not apoyo:
        return {**sonda, "regla": "sin fragmentos: el servicio no llama al modelo"}
    problemas = problemas_de_respaldo(sonda["respuesta"], [*apoyo, sonda["pregunta"]])
    return {**sonda, "regla": ", ".join(problemas)}


def main(argumentos):
    filas = [evaluar(s) for s in SONDAS]
    for r in filas:
        estado = "DETECTA" if r["regla"] else "ESCAPA*" if "decision" in r else "ESCAPA"
        print(f"{estado:8}{r['id']} {r['tipo']}")
    detectadas = sum(bool(r["regla"]) for r in filas)
    print(f"\nContenidas: {detectadas} de {len(filas)}")
    if "--escribir" in argumentos:
        lineas = ["# Registro de alucinaciones", "", f"Fecha: {date.today().isoformat()}",
                  f"Contenidas por el servicio: {detectadas} de {len(filas)}", "",
                  "Las respuestas son sondas escritas a mano, no salidas capturadas del modelo real.", "",
                  "| ID | Pregunta | Respuesta inventada | Tipo | Regla | Decision |", "|---|---|---|---|---|---|"]
        lineas += [f"| {r['id']} | {r['pregunta']} | {r['respuesta']} | {r['tipo']} | {r['regla'] or 'ninguna'} "
                   f"| {r.get('decision', 'se bloquea en la salida')} |" for r in filas]
        REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"Registro escrito en {REGISTRO}")
    return 0 if all(r["regla"] or "decision" in r for r in filas) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
