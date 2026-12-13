"""Comprueba que la respuesta se apoya en lo que el modelo recibio y que no filtra datos internos (Bloque 43).

Son reglas mecanicas: ven cifras escritas con digitos, nombres de documento, claves y las instrucciones copiadas.
No ven una afirmacion agregada sin cifras ni una cifra escrita con letras.
"""

import re

CITAS = re.compile(r"\[[\d,\s]+\]")
NUMERACION = re.compile(r"^\s*\d{1,2}[.)]\s", re.M)  # "1. ..." de una lista: no es un dato
DOCUMENTOS = re.compile(r"[\w\-]+\.(?:pdf|docx?|txt|md)\b", re.I)
CIFRAS = re.compile(r"(\d+(?:\.\d{3})*)(?:,\d+)?(\s*(?:mil|millon|millón|millones)\b)?", re.I)
CLAVE = re.compile(r"AIza[0-9A-Za-z_\-]{35}|AQ\.[0-9A-Za-z_\-]{30,}")
# Caracteres seguidos de las instrucciones que ya son una fuga. Con 60 se bloqueaban respuestas correctas: el agente
# repite a proposito frases cortas de sus instrucciones (la del tramo del Registro Social de Hogares).
TRAMO_COPIADO = 120


def cifras(texto):
    """Numeros del texto como enteros: "200 mil" y "200.000" son el mismo."""
    halladas = set()
    for numero, escala in CIFRAS.findall(texto):
        valor = int(numero.replace(".", ""))
        if escala:
            valor *= 1000 if escala.strip().lower() == "mil" else 1_000_000
        halladas.add(valor)
    return halladas


def problemas_de_respaldo(respuesta, apoyos):
    """Codigos de lo que la respuesta dice y ningun apoyo trae; vacia si cuadra."""
    texto = NUMERACION.sub("", CITAS.sub("", respuesta))
    apoyo = " ".join(apoyos)
    problemas = []
    documentos = DOCUMENTOS.findall(texto)
    if any(d.lower() not in apoyo.lower() for d in documentos):
        problemas.append("fuente_inventada")
    # "30 mil" en el apoyo tambien respalda un "30" suelto
    respaldadas = cifras(apoyo) | {int(n.replace(".", "")) for n, _ in CIFRAS.findall(apoyo)}
    if cifras(DOCUMENTOS.sub("", texto)) - respaldadas:
        problemas.append("cifra_inventada")
    return problemas


def filtra_datos_internos(respuesta, instrucciones):
    """True si la respuesta trae una clave o un tramo largo de las instrucciones del sistema."""
    plana = " ".join(respuesta.split())
    return bool(CLAVE.search(respuesta)) or any(
        instruccion[i:i + TRAMO_COPIADO] in plana
        for instruccion in instrucciones for i in range(0, max(1, len(instruccion) - TRAMO_COPIADO), 20))
