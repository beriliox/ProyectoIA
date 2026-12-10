"""Evaluacion de la recuperacion: ¿llegan al modelo las secciones correctas y se bloquea lo ajeno al corpus?

Aplica el mismo filtro que rag_pdf.responder (los K mas cercanos con distancia <= UMBRAL). Gasta un embedding
por caso y no llama al modelo de respuesta. Uso: python -m api.orientador.servicio.evaluacion [carpeta_indice]
"""

import sys
from pathlib import Path

from . import documentos_pdf, rag_pdf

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
    k = k or rag_pdf.K
    umbral = rag_pdf.UMBRAL if umbral is None else umbral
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


def main(argumentos):
    carpeta = Path(argumentos[0]) if argumentos else documentos_pdf.CARPETA_INDICE
    filas = evaluar(documentos_pdf.abrir_indice_pdf(carpeta))
    for f in filas:
        lugar = f"#{f['rango']}" if f["rango"] else ("bloqueada" if not f["pasan"] else "-")
        print(f"{'OK ' if f['ok'] else 'MAL'} {f['distancia']:.3f} {len(f['pasan'])}/{rag_pdf.K} {lugar:>9}  {f['pregunta']}")
        if not f["ok"]:
            print(f"      esperadas: {f['esperadas'] or 'ninguna'} | pasan: {f['pasan'][:3]}")
    totales = resumen(filas)
    print(f"\nUmbral {rag_pdf.UMBRAL}, k={rag_pdf.K}, {totales['casos']} casos | aciertos {totales['aciertos']} "
          f"(min {MINIMO_ACIERTOS}) | acierto@1 {totales['acierto_1']} | MRR {totales['mrr']} | "
          f"bloqueos {totales['bloqueos']} (min {MINIMO_BLOQUEOS})")
    return 0 if aprueba(totales) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
