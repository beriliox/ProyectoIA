"""Registro de la prueba de transferencia (Bloque 45).

Lo llena el autor MIENTRAS otra persona pone en marcha el proyecto usando solo README.md y docs/api.md.
Se anota lo que paso, no lo que se quiso decir. No se inventa ni se completa de memoria.

Pasada: {"numero": 1, "minutos": 0, "preguntas_al_autor": 0, "llego_a_respuesta": True}
Observacion: {"id": "T-01", "pasada": 1, "momento": "...", "que_paso": "...", "pregunto": False,
              "causa": "documentacion|entorno|expectativa|producto", "arreglo": "...", "estado": "resuelta|declarada",
              "verificacion": ("docs/api.md", "frase que debe aparecer")}  # si es del producto: "ref": "LIM-05"
"""

LECTOR = ""  # quien hizo la prueba (sin datos personales) y en que sistema
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")
PASADAS = []
OBSERVACIONES = []
