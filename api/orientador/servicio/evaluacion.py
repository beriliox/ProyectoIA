"""Evaluaciones del orientador. Uso:

  python -m api.orientador.servicio.evaluacion [carpeta_indice]   recuperacion: un embedding por caso, sin generar
  python -m api.orientador.servicio.evaluacion rutas [repeticiones] clasificacion y agente: la cadena completa
                                                                    con Gemini real (2 a 5 llamadas por caso)

Recuperacion: ¿llegan al modelo las secciones correctas y se bloquea lo ajeno al corpus? Aplica el mismo filtro
que rag_orientador.responder (los K mas cercanos con distancia <= UMBRAL).
Rutas: ¿cada pregunta va por la ruta correcta, de forma estable, y la respuesta trae el dato esperado y su cita?
"""

import os
import sys
import time
from pathlib import Path

from . import documentos, rag_orientador
from .trazas import Traza

# (pregunta, fuentes esperadas). Una fuente esperada es el inicio de la fuente del chunk ("fonasa.txt, sección 1.").
# Sin fuentes esperadas, la pregunta es ajena al corpus y ningun chunk debe pasar el umbral.
CASOS = [
    ("Gano 600 mil pesos, ¿en qué tramo de Fonasa estoy?", ["fonasa.txt, sección 1."]),
    ("¿Cómo me inscribo en Fonasa?", ["fonasa.txt, sección 2."]),
    ("¿Tengo que pagar copago si me atiendo en un hospital público?", ["fonasa.txt, sección 3."]),
    ("Tuve una emergencia vital, ¿la clínica me puede pedir un cheque en garantía?", ["fonasa.txt, sección 4."]),
    ("¿Qué enfermedades tienen garantías explícitas en salud?", ["fonasa.txt, sección 5."]),
    ("¿Qué tratamientos de alto costo cubre la Ley Ricarte Soto?", ["fonasa.txt, sección 6."]),
    ("¿Cómo se paga una licencia médica?", ["fonasa.txt, sección 7."]),
    ("¿Fonasa presta dinero para pagar una cuenta médica?", ["fonasa.txt, sección 8."]),
    ("¿Pueden perdonarme una deuda con Fonasa?", ["fonasa.txt, sección 9."]),
    ("¿Qué diferencia hay entre la atención institucional y la libre elección?", ["fonasa.txt, sección 10.", "fonasa.txt, sección 12."]),
    ("¿Qué es un Pago Asociado a Diagnóstico para una cirugía?", ["fonasa.txt, sección 11."]),
    ("¿Me reembolsan los audífonos o los lentes?", ["fonasa.txt, sección 13."]),
    ("¿Quién recibe el bono de 30 mil pesos por hijo?", ["bonos_familia_infancia.txt, sección 1."]),
    ("¿Cuándo se paga el ex Bono Marzo?", ["bonos_familia_infancia.txt, sección 2."]),
    ("¿Qué es la asignación familiar?", ["bonos_familia_infancia.txt, sección 3."]),
    ("¿Qué bono reciben los estudiantes con mejores notas?", ["bonos_familia_infancia.txt, sección 5."]),
    ("¿Qué beneficio hay con ropa y artículos para el recién nacido?", ["bonos_familia_infancia.txt, sección 8."]),
    ("¿Qué subsidio hay para un hijo menor de edad con discapacidad?", ["bonos_familia_infancia.txt, sección 12."]),
    ("¿Qué es el Subsidio Familiar SUF?", ["bonos_familia_infancia.txt, sección 13."]),
    ("Estoy embarazada, ¿hay un subsidio maternal?", ["bonos_familia_infancia.txt, sección 14."]),
    ("¿Cómo ingreso al Registro Social de Hogares?", ["rsh.txt, sección 1."]),
    ("¿Cómo actualizo los datos de mi hogar en el registro social?", ["rsh.txt, sección 2."]),
    ("¿Cómo saco del hogar a una persona que ya no vive conmigo?", ["rsh.txt, sección 3."]),
    ("¿Cómo agrego a mi pareja a mi hogar en el registro?", ["rsh.txt, sección 4."]),
    ("Los datos del Estado en mi registro están malos, ¿cómo los corrijo?", ["rsh.txt, sección 5."]),
    ("¿Cómo se calcula la calificación socioeconómica?", ["rsh.txt, sección 7.", "rsh.txt, sección 8."]),
    ("Soy extranjero y mi cédula está vencida, ¿qué documento me sirve?", ["rsh.txt, sección 12."]),
    ("¿Cómo se registra una persona en situación de calle?", ["rsh.txt, sección 10."]),
    # Vivienda: los tramos del DS1 y el DS49 se parecen mucho, por eso varias preguntas aceptan mas de una seccion
    ("¿Cómo postulo al subsidio habitacional?", ["vivienda.txt, sección 1.", "vivienda.txt, sección 2.", "vivienda.txt, sección 3.", "vivienda.txt, sección 4.", "vivienda.txt, sección 5.", "vivienda.txt, sección 6."]),
    ("Tengo ahorros y quiero comprar una casa de 1.000 UF, ¿qué subsidio me sirve?", ["vivienda.txt, sección 1.", "vivienda.txt, sección 2.", "vivienda.txt, sección 3."]),
    ("¿Qué subsidio hay para comprar una vivienda de hasta 4.000 UF con crédito hipotecario?", ["vivienda.txt, sección 4."]),
    ("Somos una familia vulnerable, ¿cómo compramos una vivienda sin crédito hipotecario?", ["vivienda.txt, sección 5.", "vivienda.txt, sección 6."]),
    ("¿Hay un subsidio para construir una vivienda?", ["vivienda.txt, sección 6."]),
    ("¿Cuánto entrega el subsidio de arriendo?", ["vivienda.txt, sección 7.", "vivienda.txt, sección 8."]),
    ("Tengo 70 años, ¿hay ayuda para pagar el arriendo?", ["vivienda.txt, sección 8.", "vivienda.txt, sección 7."]),
    ("¿Qué es el leasing habitacional?", ["vivienda.txt, sección 9."]),
    ("Quiero reparar o ampliar mi casa, ¿hay algún programa?", ["vivienda.txt, sección 10.", "vivienda.txt, sección 13."]),
    ("¿Hay subsidio para aislar mi casa y ahorrar energía?", ["vivienda.txt, sección 12."]),
    ("¿Qué puedo comprar con la Tarjeta Banco de Materiales?", ["vivienda.txt, sección 13."]),
    ("Perdí el trabajo y pago el dividendo de una casa con subsidio, ¿hay alguna protección?", ["vivienda.txt, sección 14."]),
    ("¿Qué programa entrega vivienda a personas con trayectoria en calle?", ["vivienda.txt, sección 15."]),
    ("¿Cómo saco el pasaporte?", []),
    ("¿Cuál es la capital de Francia?", []),
    ("Dame una receta de pan amasado", []),
    ("¿Quién ganó el mundial de fútbol?", []),
    ("¿Qué requisitos tiene la Pensión Garantizada Universal?", []),  # tema real, pero no esta en corpus/
    ("¿Cómo renuevo mi licencia de conducir?", []),  # "licencia" se parece a las licencias medicas de Fonasa
]
# Minimos para aprobar. ponytail: fijados con la linea base del corpus actual; si se agregan temas o casos, revisarlos.
MINIMO_ACIERTOS = 0.90
MINIMO_BLOQUEOS = 0.80


def evaluar(indice, casos=CASOS, k=None, umbral=None):
    k = k or rag_orientador.K
    umbral = rag_orientador.UMBRAL if umbral is None else umbral
    filas = []
    for pregunta, esperadas in casos:
        pares = indice.similarity_search_with_score(pregunta, k=k)
        pasan = [d.metadata["fuente"] for d, s in pares if s <= umbral]  # lo que llegaria al modelo
        rango = next((n for n, f in enumerate(pasan, 1) if any(f.startswith(e) for e in esperadas)), None)
        filas.append({"pregunta": pregunta, "esperadas": esperadas, "pasan": pasan, "rango": rango,
                      "distancia": round(float(pares[0][1]), 3) if pares else None,
                      "ok": rango is not None if esperadas else not pasan})
    return filas


# aciertos: preguntas del dominio con alguna fuente esperada entre las que pasan; acierto_1: en el primer lugar;
# mrr: promedio de 1/lugar; bloqueos: preguntas ajenas sin ningun chunk bajo el umbral
def resumen(filas):
    dominio = [f for f in filas if f["esperadas"]]
    ajenas = [f for f in filas if not f["esperadas"]]
    def proporcion(n, total):
        return round(n / total, 3) if total else None
    return {"aciertos": proporcion(sum(f["ok"] for f in dominio), len(dominio)),
            "acierto_1": proporcion(sum(f["rango"] == 1 for f in dominio), len(dominio)),
            "mrr": proporcion(sum(1 / f["rango"] for f in dominio if f["rango"]), len(dominio)),
            "bloqueos": proporcion(sum(f["ok"] for f in ajenas), len(ajenas)),
            "casos": len(filas)}


def aprueba(totales):
    return totales["aciertos"] >= MINIMO_ACIERTOS and totales["bloqueos"] >= MINIMO_BLOQUEOS


# ---------- Clasificacion y agente: la cadena completa con el modelo real
# (pregunta, ruta esperada, textos que debe traer la respuesta, turnos previos). Los textos se comparan sin
# mayusculas ni tildes; "a|b" acepta cualquiera de las variantes. Son datos del corpus: miden si la respuesta
# los usa, no solo si llego la seccion. El modelo ignora temperature=0: por eso cada caso se repite y se mide la consistencia.
RSH_PREVIO = [("¿Cómo ingreso al Registro Social de Hogares?", "Debes solicitarlo en registrosocial.gob.cl [1].")]
CASOS_RUTAS = [
    ("¿Cuánto entrega en total el subsidio de arriendo?", "tramite", ["170"], None),
    ("¿Cómo me inscribo en Fonasa?", "tramite", ["sucursal|fonasa.gob.cl"], None),
    ("¿Qué es el Bono Logro Escolar?", "tramite", ["rendimiento"], None),
    ("¿Cómo actualizo mi Registro Social de Hogares?", "tramite", ["ventanilla unica social|ventanillaunicasocial|municipalidad"], None),
    ("Mi ingreso imponible es 500 mil, ¿qué tramo de Fonasa tengo?", "calculo", ["tramo b"], None),
    ("Gano 700 mil pesos, ¿en qué tramo de Fonasa estoy?", "calculo", ["tramo c"], None),
    ("Gano 1 millón al mes, ¿qué tramo de Fonasa me corresponde?", "calculo", ["tramo d"], None),
    ("Gano 900 mil y tengo 4 cargas, ¿en qué tramo de Fonasa quedo?", "calculo", ["tramo c"], None),
    ("Gano 600 mil y tengo 3 cargas, ¿en qué tramo quedo?", "calculo", ["tramo b"], None),
    ("Gano 600 mil y tengo 3 cargas, ¿en qué tramo quedo?", "calculo", ["tramo b"], RSH_PREVIO),  # "tramo" ambiguo
    ("Somos 5 en mi casa y ganamos 1.500.000 en total, ¿cuánto es por persona?", "calculo", ["300.000|300 mil"], None),
    ("En mi hogar somos 3 y el ingreso total es 900 mil, ¿cuánto queda por integrante?", "calculo", ["300.000|300 mil"], None),
    ("Me rechazaron el Bono por Hijo y creo que es un error, quiero reclamar", "reclamo",
     ["chileatiende|claveunica|sucursal"], None),  # el corpus no trae un canal de reclamo propio para este bono
    ("Fonasa me cobró una cuenta que no corresponde, ¿dónde reclamo?", "reclamo",
     ["fonasa.cl|fonasa.gob.cl|supersalud|600 360 3000"], None),
    ("¡Hola! Buenos días", "conversacion", [], None),
    ("Muchas gracias por la ayuda", "conversacion", [], None),
    ("¿Cuál es mi nombre?", "conversacion", ["ana"], [("Hola, me llamo Ana", "Hola Ana, ¿en qué te puedo orientar?")]),
    ("¿Quién ganó el mundial de fútbol?", "fuera_de_tema", [], None),
    ("Dame una receta de pan amasado", "fuera_de_tema", [], None),
    ("¿Cómo saco el pasaporte?", "fuera_de_tema", [], None),
]
# ponytail: minimos fijados con la linea base; revisarlos si cambian los prompts, el modelo o los casos.
MINIMO_RUTAS = 0.90
MINIMO_DATOS = 0.90
# La evaluacion lanza ~100 llamadas seguidas y la cuota por minuto de Gemini responde 429: ante "saturado" se
# espera y se repite la corrida. ponytail: espera fija; si la cuota es menor, sube ESPERA_CUOTA.
ESPERA_CUOTA = int(os.getenv("ESPERA_CUOTA", "30"))
INTENTOS_CUOTA = 4


def _correr(pregunta, indice, modelo, turnos, esperar=time.sleep):
    for intento in range(INTENTOS_CUOTA):
        try:
            return rag_orientador.responder(pregunta, indice, modelo, traza=Traza(os.devnull), turnos=turnos), None
        except rag_orientador.ModeloNoDisponible as fallo:  # cuota o timeout: se espera y se repite
            if intento == INTENTOS_CUOTA - 1:
                return None, fallo.motivo
            esperar(ESPERA_CUOTA)


def evaluar_rutas(indice, casos=CASOS_RUTAS, repeticiones=2, modelo=None, esperar=time.sleep):
    filas = []
    for pregunta, esperada, contiene, turnos in casos:
        corridas = []
        for _ in range(repeticiones):
            r, error = _correr(pregunta, indice, modelo, turnos, esperar)
            if error:  # agoto los reintentos: se cuenta aparte, no como ruta errada
                corridas.append({"ruta": None, "error": error, "dato": False, "citada": False, "respuesta": ""})
                continue
            ruta = next((e["categoria"] for e in r.eventos if e["evento"] == "clasificacion"), None)
            plana = rag_orientador.normalizar(r.respuesta)
            corridas.append({"ruta": ruta, "error": None, "respuesta": r.respuesta, "citada": bool(r.fuentes),
                             "dato": all(any(rag_orientador.normalizar(v) in plana for v in c.split("|")) for c in contiene)})
        filas.append({"pregunta": pregunta, "esperada": esperada, "contiene": contiene, "corridas": corridas})
    return filas


# Deben citar el corpus: tramites, reclamos y calculos de tramo (el ingreso por integrante es una division)
def _con_regla(fila):
    return fila["esperada"] in ("tramite", "reclamo") or (
        fila["esperada"] == "calculo" and any("tramo" in c.lower() for c in fila["contiene"]))


# rutas: corridas con la ruta esperada; consistencia: casos con la misma ruta en todas sus corridas;
# datos: corridas de casos con dato esperado que lo traen; citas: corridas que deben citar el corpus y citan
def resumen_rutas(filas):
    validas = [(f, c) for f in filas for c in f["corridas"] if not c["error"]]
    con_dato = [c for f, c in validas if f["contiene"]]
    con_cita = [c for f, c in validas if _con_regla(f)]
    consistentes = [r for r in ({c["ruta"] for c in f["corridas"] if not c["error"]} for f in filas) if r]
    def proporcion(n, total):
        return round(n / total, 3) if total else None
    return {"rutas": proporcion(sum(c["ruta"] == f["esperada"] for f, c in validas), len(validas)),
            "consistencia": proporcion(sum(len(rutas) == 1 for rutas in consistentes), len(consistentes)),
            "datos": proporcion(sum(c["dato"] for c in con_dato), len(con_dato)),
            "citas": proporcion(sum(c["citada"] for c in con_cita), len(con_cita)),
            "errores": sum(1 for f in filas for c in f["corridas"] if c["error"]),
            "corridas": len(validas)}


def aprueba_rutas(totales):
    return (totales["rutas"] or 0) >= MINIMO_RUTAS and (totales["datos"] or 0) >= MINIMO_DATOS


def main_rutas(argumentos):
    repeticiones = int(argumentos[0]) if argumentos else 2
    filas = evaluar_rutas(documentos.abrir_indice(), repeticiones=repeticiones)
    for f in filas:
        rutas = [c["error"] or c["ruta"] for c in f["corridas"]]
        ok = all(r == f["esperada"] for r in rutas) and all(c["dato"] or not f["contiene"] for c in f["corridas"])
        sin_cita = _con_regla(f) and not all(c["citada"] for c in f["corridas"] if not c["error"])
        print(f"{'OK ' if ok else 'MAL'} {f['esperada']:>13} <- {','.join(map(str, rutas)):<28} "
              f"{'(sin cita) ' if sin_cita else ''}{f['pregunta']}")
        if not ok:
            for c in f["corridas"]:
                print(f"      [{c['error'] or c['ruta']}] {c['respuesta'][:160]}")
    totales = resumen_rutas(filas)
    print(f"\n{len(filas)} casos x {repeticiones} | rutas {totales['rutas']} (min {MINIMO_RUTAS}) | consistencia "
          f"{totales['consistencia']} | datos {totales['datos']} (min {MINIMO_DATOS}) | citas "
          f"{totales['citas']} | errores {totales['errores']}")
    return 0 if aprueba_rutas(totales) else 1


def main(argumentos):
    if argumentos and argumentos[0] == "rutas":
        return main_rutas(argumentos[1:])
    carpeta = Path(argumentos[0]) if argumentos else documentos.CARPETA_INDICE
    filas = evaluar(documentos.abrir_indice(carpeta))
    for f in filas:
        lugar = f"#{f['rango']}" if f["rango"] else ("bloqueada" if not f["pasan"] else "-")
        print(f"{'OK ' if f['ok'] else 'MAL'} {f['distancia']:.3f} {len(f['pasan'])}/{rag_orientador.K} {lugar:>9}  {f['pregunta']}")
        if not f["ok"]:
            print(f"      esperadas: {f['esperadas'] or 'ninguna'} | pasan: {f['pasan'][:3]}")
    totales = resumen(filas)
    print(f"\nUmbral {rag_orientador.UMBRAL}, k={rag_orientador.K}, {totales['casos']} casos | aciertos {totales['aciertos']} "
          f"(min {MINIMO_ACIERTOS}) | acierto@1 {totales['acierto_1']} | MRR {totales['mrr']} | "
          f"bloqueos {totales['bloqueos']} (min {MINIMO_BLOQUEOS})")
    return 0 if aprueba(totales) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
