"""Trazas del orientador: una linea JSON por etapa de cada consulta, para ver y evaluar el flujo completo.

Independiente del registro del Gate 2 (src/servicio_rag.py). Por omision no guarda texto de personas: solo largos,
huellas, fuentes y distancias. Con TRAZAS_CONTENIDO=1 (solo desarrollo) agrega la pregunta ya sin RUT ni correos.

    python -m api.orientador.servicio.trazas ultimas [N]   # el flujo de las ultimas N consultas
    python -m api.orientador.servicio.trazas ver TRACE_ID   # el flujo de una consulta
    python -m api.orientador.servicio.trazas resumen        # consultas, estados, latencia, tokens y costo
"""

import hashlib
import json
import os
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

ARCHIVO = Path(os.environ.get("TRAZAS_ARCHIVO") or Path(__file__).resolve().parents[1] / "logs" / "trazas.jsonl")
_cerrojo = threading.Lock()


def huella(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


class Traza:
    """Una consulta = una traza. Guarda los eventos en memoria y los agrega al archivo, uno por linea."""

    def __init__(self, archivo=None, contenido=None):
        self.trace_id = "trace-" + uuid.uuid4().hex[:8]
        self.archivo = Path(archivo) if archivo else ARCHIVO
        self.con_contenido = os.environ.get("TRAZAS_CONTENIDO") == "1" if contenido is None else contenido
        self.eventos = []
        self._inicio = time.perf_counter()

    def transcurrido_ms(self):
        return round((time.perf_counter() - self._inicio) * 1000)

    def evento(self, nombre, **campos):
        e = {"ts": datetime.now().isoformat(timespec="milliseconds"), "trace_id": self.trace_id, "evento": nombre,
             "ms": self.transcurrido_ms(), **campos}
        self.eventos.append(e)
        try:  # una falla del registro no debe romper la consulta: queda en memoria
            with _cerrojo:
                self.archivo.parent.mkdir(parents=True, exist_ok=True)
                with self.archivo.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(e, ensure_ascii=False) + "\n")
        except OSError:
            pass
        return e

    # Campos con texto: solo existen si se pidio guardar contenido
    def contenido(self, **campos):
        return campos if self.con_contenido else {}


# ---------- Lectura: ver el flujo de una consulta
def leer(archivo=None):
    ruta = Path(archivo) if archivo else ARCHIVO
    if not ruta.is_file():
        return []
    eventos = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        try:
            eventos.append(json.loads(linea))
        except json.JSONDecodeError:  # una linea cortada no impide leer las demas
            continue
    return eventos


def agrupar(eventos):
    consultas = {}
    for e in eventos:
        consultas.setdefault(e["trace_id"], []).append(e)
    return consultas


def _detalle(e):
    partes = []
    for clave, valor in e.items():
        if clave in ("ts", "trace_id", "evento", "ms"):
            continue
        if clave == "resultados":  # recuperacion: chunk(distancia)
            valor = " ".join(f"{r['chunk_id'].split(':', 1)[-1]}({r['distancia']:.3f})" for r in valor)
        elif isinstance(valor, (list, dict)):
            valor = json.dumps(valor, ensure_ascii=False)
        partes.append(f"{clave}={str(valor)[:90]}")
    return "  ".join(partes)


def mostrar(eventos):
    primero = eventos[0]
    print(f"\n{primero['trace_id']}  {primero['ts']}")
    for e in eventos:
        print(f"  +{e['ms']:>5} ms  {e['evento']:<20} {_detalle(e)}")


def resumen(eventos):
    consultas = agrupar(eventos)
    estados, latencias, tokens, costo = {}, [], 0, 0.0
    for traza in consultas.values():
        fin = next((e for e in traza if e["evento"] == "consulta_terminada"), None)
        if fin:
            estados[fin["estado"]] = estados.get(fin["estado"], 0) + 1
            latencias.append(fin["latencia_total_ms"])
        for e in traza:
            if e["evento"] == "generacion":
                tokens += e.get("total_tokens") or 0
                costo += e.get("costo_usd") or 0.0
    latencias.sort()
    return {"consultas": len(consultas), "estados": estados,
            "latencia_ms_mediana": latencias[len(latencias) // 2] if latencias else None,
            "latencia_ms_max": latencias[-1] if latencias else None,
            "tokens_totales": tokens, "costo_usd": round(costo, 6)}


def main(argumentos):
    comando = argumentos[0] if argumentos else "ultimas"
    eventos = leer()
    if not eventos:
        print(f"Sin trazas en {ARCHIVO}")
        return 0
    consultas = agrupar(eventos)
    if comando == "resumen":
        print(json.dumps(resumen(eventos), ensure_ascii=False, indent=2))
    elif comando == "ver":
        if len(argumentos) < 2 or argumentos[1] not in consultas:
            print("Uso: ver TRACE_ID (alguno de: " + ", ".join(list(consultas)[-5:]) + ")")
            return 1
        mostrar(consultas[argumentos[1]])
    else:
        for traza in list(consultas.values())[-int(argumentos[1] if len(argumentos) > 1 else 3):]:
            mostrar(traza)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
