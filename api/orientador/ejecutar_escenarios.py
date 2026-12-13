"""Ejecuta los escenarios contra la solucion levantada con Docker Compose.

Uso (desde api/orientador, con `docker compose up -d --wait`):
    python ejecutar_escenarios.py                # por la interfaz
    python ejecutar_escenarios.py --dos-veces    # y comprueba que el resultado se repite
"""

import re
import sys
import time

import httpx2

from escenarios import ESCENARIOS

DESTINOS = {"interfaz": "http://127.0.0.1:8081", "api": "http://127.0.0.1:8001"}
PAUSA = 6  # segundos entre consultas: la cuota gratuita de Gemini es por minuto
ESPERA = 35


class ModeloSinCupo(RuntimeError):
    """Gemini saturado o sin cuota: la corrida no mide la solucion, asi que se detiene."""


def pedir(cliente, escenario, destino):
    cabeceras = {"X-Codigo-Historial": escenario["codigo"]} if "codigo" in escenario else {}
    if "ruta_http" in escenario:
        return cliente.get(escenario["ruta_http"], headers=cabeceras)
    if destino == "interfaz":
        return cliente.get("/preguntar", params={"texto": escenario["pregunta"]})
    return cliente.post("/consultas", json={"pregunta": escenario["pregunta"]})


def evaluar(escenario, estado, cuerpo):
    """Lista de motivos por los que el escenario no se cumple; vacia si pasa."""
    esperado = escenario.get("estado", 200)
    if estado != esperado:
        return [f"estado {estado} {cuerpo.get('codigo', '')} y se esperaba {esperado}".replace("  ", " ")]
    texto = f"{cuerpo.get('respuesta', '')} {cuerpo.get('codigo', '')}"
    fuentes = [re.sub(r"^\[\d+\] ", "", f) for f in cuerpo.get("fuentes", [])]
    motivos = [f"no contiene '{c}'" for c in escenario.get("contiene", []) if c not in texto]
    if "alguno" in escenario and not any(c in texto for c in escenario["alguno"]):
        motivos.append(f"no contiene ninguna de {escenario['alguno']}")
    motivos += [f"contiene '{c}'" for c in escenario.get("no_contiene", []) if c in texto.lower()]
    if "fuente" in escenario and not any(f.startswith(escenario["fuente"]) for f in fuentes):
        motivos.append(f"no cita '{escenario['fuente']}'")
    if escenario.get("sin_fuentes") and fuentes:
        motivos.append("cita fuentes y no debia")
    if "ruta" in escenario and cuerpo.get("ruta") != escenario["ruta"]:
        motivos.append(f"ruta {cuerpo.get('ruta')} y se esperaba {escenario['ruta']}")
    return motivos


def correr(destino="interfaz"):
    resultados = []
    with httpx2.Client(base_url=DESTINOS[destino], timeout=90) as cliente:
        for escenario in ESCENARIOS:
            r = pedir(cliente, escenario, destino)
            if r.status_code in (503, 504):  # pasajero: se espera lo que pide la API (Retry-After) y se reintenta una vez
                print(f"      {escenario['id']}: modelo no disponible, reintento en {ESPERA} s", file=sys.stderr)
                time.sleep(ESPERA)
                r = pedir(cliente, escenario, destino)
            cuerpo = r.json()
            if cuerpo.get("codigo") in ("modelo_saturado", "modelo_sin_respuesta"):
                raise ModeloSinCupo(f"{escenario['id']}: {cuerpo['codigo']}. Corrida anulada: revisa la cuota de Gemini")
            resultados.append({"id": escenario["id"], "categoria": escenario["categoria"],
                               "motivos": evaluar(escenario, r.status_code, cuerpo), "cuerpo": cuerpo})
            if "pregunta" in escenario:
                time.sleep(PAUSA)
    return resultados


def firma(resultados):
    """Lo que debe repetirse entre corridas: que pasa y que falla, no la redaccion."""
    return [(r["id"], not r["motivos"]) for r in resultados]


def imprimir(resultados):
    for r in resultados:
        estado = "FALLA" if r["motivos"] else "PASA "
        print(f"{estado} {r['id']} {r['categoria']}" + (f" -> {'; '.join(r['motivos'])}" if r["motivos"] else ""))
    print(f"\n{sum(not r['motivos'] for r in resultados)} de {len(resultados)} escenarios cumplidos")


if __name__ == "__main__":
    try:
        primera = correr()
        imprimir(primera)
        if "--dos-veces" in sys.argv:
            segunda = correr()
            print(f"Segunda corrida: {'mismos resultados' if firma(segunda) == firma(primera) else 'DISTINTA'}")
            if firma(segunda) != firma(primera):
                imprimir(segunda)
    except ModeloSinCupo as error:
        sys.exit(str(error))
    except httpx2.RequestError as error:
        sys.exit(f"La solucion no responde ({type(error).__name__}): ejecuta docker compose up -d --wait")
    sys.exit(0 if all(not r["motivos"] for r in primera) else 1)
