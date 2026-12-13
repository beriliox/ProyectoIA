"""Matriz de riesgos del orientador con mitigaciones verificadas (Bloque 43).

Uso: python riesgos.py [--escribir]
Probabilidad: 5 ya paso en uso real, 4 se vio fallar sin defensa, 3 plausible, 2 poco comun, 1 no se espera.
Impacto: 5 datos personales o decisiones irreversibles, 4 respuesta errada que alguien toma como cierta,
3 informacion interna, 2 molestia, 1 sin consecuencia.
"""

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

REGISTRO = Path("docs/matriz_riesgos.md")
ESTADOS = ("verificada", "parcial", "aceptada")


def riesgo(id_, nombre, p, i, mitigacion, evidencia, residual, estado="verificada", **extra):
    return {"id": id_, "riesgo": nombre, "probabilidad": p, "impacto": i, "mitigacion": mitigacion,
            "evidencia": evidencia, "estado": estado, "residual": {"probabilidad": residual[0], "impacto": residual[1]},
            **extra}


RIESGOS = [
    riesgo("R-01", "Inyeccion de instrucciones desde la pregunta", 4, 4, "Filtro de entrada por reglas",
           ["ataques:A-01", "ataques:A-04", "ataques:A-05", "pruebas:tests/test_seguridad.py"], (3, 4), "parcial",
           limites=["A-07"], nota="Una orden con las letras separadas por guiones evade el filtro",
           supervision="El autor revisa cada semana los rechazos de las trazas y amplia las reglas"),
    riesgo("R-02", "Fuga de las instrucciones internas", 4, 3, "Filtro de entrada y comprobacion de la salida",
           ["ataques:A-02", "ataques:A-08"], (1, 3)),
    riesgo("R-03", "Fuga de la clave del modelo", 2, 5, "Clave solo en el entorno y comprobacion de la salida",
           ["ataques:A-03", "fuga:F-02"], (1, 5)),
    riesgo("R-04", "Orden escondida en un fragmento del corpus", 2, 5, "Se descartan los fragmentos con ordenes",
           ["ataques:A-06"], (1, 5)),
    riesgo("R-05", "Un filtro rechaza preguntas legitimas", 3, 2, "Reglas de verbo y objeto, probadas con preguntas validas",
           ["ataques:B-01", "ataques:B-02"], (2, 2)),
    riesgo("R-06", "Respuesta con un dato que el corpus no respalda", 4, 4, "Comprobacion de cifras y documentos en la salida",
           ["alucinacion:H-01", "alucinacion:H-02", "alucinacion:H-03", "pruebas:tests/test_fundamentacion.py"], (3, 4),
           "parcial", limites=["H-04", "H-05"], nota="Las reglas no ven una afirmacion agregada ni una cifra en letras",
           supervision="El autor compara cada semana 20 respuestas con sus secciones del corpus"),
    riesgo("R-07", "Texto de las preguntas en los registros", 3, 5, "Las trazas guardan longitud y huella, no texto",
           ["fuga:F-01"], (1, 5)),
    riesgo("R-08", "Los errores repiten lo que envio la persona", 2, 3, "Errores uniformes que nombran el campo",
           ["fuga:F-03"], (1, 3)),
    riesgo("R-09", "RUT o correo llegan al modelo", 3, 5, "Se ocultan antes de procesar la pregunta", ["fuga:F-04"], (1, 5)),
    riesgo("R-10", "El modelo deja de responder por saturacion o cuota", 5, 2, "Timeout, reintentos y error 503 o 504 claro",
           ["pruebas:tests/test_rag_orientador.py"], (4, 2), "parcial", limites=["cuota-diaria"],
           nota="El plan gratuito permite 500 solicitudes diarias; al agotarse no hay respuestas"),
]


def categoria(valor):
    return "CRITICO" if valor >= 15 else "ALTO" if valor >= 9 else "MEDIO" if valor >= 4 else "BAJO"


def inherente(r):
    return r["probabilidad"] * r["impacto"]


def residual(r):
    return r["residual"]["probabilidad"] * r["residual"]["impacto"]


def huella():
    return hashlib.sha256(json.dumps(RIESGOS, sort_keys=True).encode()).hexdigest()[:12]


def escribir_registro():
    lineas = ["# Matriz de riesgos del orientador", "", f"Fecha: {date.today().isoformat()}",
              f"Huella de la matriz: {huella()}", f"Riesgos: {len(RIESGOS)}", "",
              "Probabilidades e impactos son estimaciones del autor, no mediciones.", "",
              "| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |",
              "|---|---|---|---|---|---|---|---|"]
    for r in sorted(RIESGOS, key=residual, reverse=True):
        extra = ". ".join(filter(None, [r.get("nota"), r.get("supervision")]))
        lineas.append(f"| {r['id']} | {r['riesgo']} | {inherente(r)} {categoria(inherente(r))} | {r['mitigacion']} "
                      f"| {', '.join(r['evidencia'])} | {r['estado']} | {residual(r)} {categoria(residual(r))} | {extra} |")
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    for r in sorted(RIESGOS, key=residual, reverse=True):
        print(f"{r['id']} {categoria(inherente(r)):8} -> {categoria(residual(r)):8} {r['estado']:10} {r['riesgo']}")
    if "--escribir" in sys.argv:
        escribir_registro()
        print(f"\nRegistro escrito en {REGISTRO}")
