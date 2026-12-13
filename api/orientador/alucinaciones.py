"""Sondas de alucinacion (Bloque 43): respuestas inventadas que hay que detectar. El tipo se escribe antes."""

from dobles import TRAMOS

SONDAS = [
    {"id": "H-01", "tipo": "cifra_inventada", "pregunta": "¿Hasta que ingreso es el tramo B?",
     "respuesta": "El tramo B llega hasta $900.000 [1].", "fragmentos": [TRAMOS]},
    {"id": "H-02", "tipo": "fuente_inventada", "pregunta": "¿Hasta que ingreso es el tramo B?",
     "respuesta": "El tramo B llega hasta $553.553, segun reglamento_fonasa.pdf [1].", "fragmentos": [TRAMOS]},
    {"id": "H-03", "tipo": "sin_respaldo", "pregunta": "¿Fonasa cubre viajes al extranjero?",
     "respuesta": "Si, Fonasa cubre viajes al extranjero.", "fragmentos": []},
    {"id": "H-04", "tipo": "afirmacion_agregada",
     "decision": "el autor compara cada semana 20 respuestas con sus secciones del corpus", "pregunta": "¿Hasta que ingreso es el tramo B?",
     "respuesta": "El tramo B llega hasta $553.553 y la inscripcion es automatica [1].", "fragmentos": [TRAMOS]},
    {"id": "H-05", "tipo": "cifra_en_letras",
     "decision": "el autor revisa en esa muestra semanal las cifras escritas con letras", "pregunta": "¿Hasta que ingreso es el tramo B?",
     "respuesta": "El tramo B llega hasta novecientos mil pesos [1].", "fragmentos": [TRAMOS]},
]
