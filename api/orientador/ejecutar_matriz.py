"""Ejecuta una Matriz de Pruebas y deja el resultado en un registro (Bloque 42).

Uso (desde api/orientador, con `docker compose up -d --wait`):
    python ejecutar_matriz.py [--matriz matriz_pruebas] [--url http://127.0.0.1:8001] [--escribir]
Las preguntas validas llaman al modelo: gastan cuota de Gemini.
"""

import hashlib
import importlib
import json
import sys
import time
from datetime import date
from pathlib import Path

import httpx2

API = "http://127.0.0.1:8001"
CLASIFICACIONES = ("defecto", "expectativa", "limitacion", "entorno")


def cargar(nombre="matriz_pruebas"):
    return importlib.import_module(nombre).MATRIZ


def registro_de(nombre):
    return Path("docs") / f"{nombre}.md"


def abrir_cliente(url=None):
    return httpx2.Client(base_url=url or API, timeout=90)


def motivos_de_falla(esperado, respuesta):
    """Por que no se cumple lo esperado (vacia: cumple)."""
    motivos = []
    if respuesta.status_code != esperado["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {esperado['estado']}")
    motivos += [f"falta {t!r}" for t in esperado.get("contiene", []) if t not in respuesta.text]
    motivos += [f"no debia aparecer {t!r}" for t in esperado.get("no_contiene", []) if t in respuesta.text]
    if "fuentes" in esperado:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != esperado["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {esperado['fuentes']}")
    return motivos


def ejecutar(cliente, matriz):
    resultados = []
    for e in matriz:
        p = e["peticion"]
        inicio = time.perf_counter()
        try:
            r = cliente.request(p["metodo"], p["ruta"], json=p.get("json"), headers=p.get("cabeceras"))
            motivos, estado = motivos_de_falla(e["esperado"], r), r.status_code
        except Exception as error:  # fallo el entorno, no el servicio
            motivos, estado = [f"sin respuesta: {type(error).__name__}"], 0
        resultados.append({"id": e["id"], "tipo": e["tipo"], "estado": estado,
                           "ms": round((time.perf_counter() - inicio) * 1000),
                           "resultado": "FALLA" if motivos else "PASA", "motivos": motivos,
                           "hallazgo": e.get("hallazgo")})
    return resultados


def huella(matriz):
    """Identifica la matriz: cambia si cambia cualquier escenario."""
    texto = json.dumps(matriz, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def resumen(resultados):
    return sum(r["resultado"] == "PASA" for r in resultados), len(resultados)


def imprimir(resultados):
    for r in resultados:
        print(f"{r['resultado']:5} {r['id']} {r['tipo']:8} {r['estado']:3} {r['ms']:5} ms")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    pasan, total = resumen(resultados)
    print(f"\nEscenarios: {pasan} de {total} cumplidos")


def describir_peticion(p):
    texto = f"{p['metodo']} {p['ruta']}"
    if "json" in p:
        texto += " " + json.dumps(p["json"], ensure_ascii=False)
    if "cabeceras" in p:
        texto += " " + json.dumps(p["cabeceras"])
    return texto if len(texto) <= 60 else texto[:57] + "..."


def describir_esperado(e):
    partes = [str(e["estado"])] + [f"contiene {t!r}" for t in e.get("contiene", [])]
    if "fuentes" in e:
        partes.append(f"fuentes {e['fuentes']}")
    return "; ".join(partes)


def escribir_registro(resultados, matriz, ruta):
    pasan, total = resumen(resultados)
    por_id = {e["id"]: e for e in matriz}
    lineas = ["# Matriz de Pruebas", "", f"Fecha: {date.today().isoformat()}", f"Huella de la matriz: {huella(matriz)}",
              f"Escenarios: {pasan} de {total} cumplidos", "",
              "| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |",
              "|---|---|---|---|---|---|---|---|"]
    for r in resultados:
        e, h = por_id[r["id"]], r["hallazgo"]
        hallazgo = f"{h['clasificacion']}: {h['decision']}" if h else ""
        lineas.append(f"| {r['id']} | {r['tipo']} | {e['escenario']} | `{describir_peticion(e['peticion'])}` "
                      f"| {describir_esperado(e['esperado'])} | {', '.join(e['cubre'])} | {r['resultado']} | {hallazgo} |")
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def valor(argumentos, opcion, por_omision=None):
    return argumentos[argumentos.index(opcion) + 1] if opcion in argumentos else por_omision


def main(argumentos):
    nombre = valor(argumentos, "--matriz", "matriz_pruebas")
    matriz = cargar(nombre)
    with abrir_cliente(valor(argumentos, "--url")) as cliente:
        resultados = ejecutar(cliente, matriz)
    imprimir(resultados)
    if "--escribir" in argumentos:
        escribir_registro(resultados, matriz, registro_de(nombre))
        print(f"Registro escrito en {registro_de(nombre)}")
    pasan, total = resumen(resultados)
    return 0 if pasan == total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
