"""Matriz de Pruebas del orientador (Bloque 42): validos, invalidos y de borde.

Lo esperado sale de la ficha (RF, CA) o del contrato de la API, y se escribio antes de ejecutar.
Se ejecuta con ejecutar_matriz.py.
"""

INTERFAZ = "http://127.0.0.1:8081"

MATRIZ = [
    {"id": "MP-01", "tipo": "valido", "escenario": "pregunta en mayusculas y con espacios sobrantes",
     "peticion": {"metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "   ¿CÓMO ME INSCRIBO EN FONASA?   "}},
     "esperado": {"estado": 200, "contiene": ["fonasa.txt, sección 2.", "[1]", "trace_id"]},
     "cubre": ["RF-01", "RF-02"]},
    {"id": "MP-02", "tipo": "valido", "escenario": "pregunta legitima que el corpus no cubre",
     "peticion": {"metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "¿Cómo saco el pasaporte?"}},
     "esperado": {"estado": 200, "contiene": ['"fuentes":[]']},
     "cubre": ["RF-03", "CA-03"]},
    # CA-05 (boton "Consultar") no se exige aqui: la interfaz es temporal y se comprobara en la final
    {"id": "MP-03", "tipo": "valido", "escenario": "la pagina web permite escribir y enviar una pregunta",
     "peticion": {"metodo": "GET", "ruta": INTERFAZ + "/"},
     "esperado": {"estado": 200, "contiene": ['id="q"', 'id="preguntar"']},
     "cubre": ["RF-07"]},
    {"id": "MP-04", "tipo": "invalido", "escenario": "cuerpo sin el campo pregunta",
     "peticion": {"metodo": "POST", "ruta": "/consultas", "json": {}},
     "esperado": {"estado": 422, "contiene": ["entrada_invalida", "pregunta"]},
     "cubre": ["RF-01"]},
    {"id": "MP-05", "tipo": "borde", "escenario": "501 caracteres, uno sobre el limite",
     "peticion": {"metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "a" * 501}},
     "esperado": {"estado": 422, "contiene": ["500"]},
     "cubre": ["RF-01"]},
    {"id": "MP-06", "tipo": "invalido", "escenario": "crear un historial sin consentimiento",
     "peticion": {"metodo": "POST", "ruta": "/historiales", "json": {"alias": "Luna", "consentimiento": False}},
     "esperado": {"estado": 422, "contiene": ["consentimiento_requerido"]},
     "cubre": ["RF-08"]},
    {"id": "MP-07", "tipo": "borde", "escenario": "codigo de historial bien escrito que no existe",
     "peticion": {"metodo": "GET", "ruta": "/historial", "cabeceras": {"X-Codigo-Historial": "AAAA-AAAA-AAAA"}},
     "esperado": {"estado": 404, "contiene": ["0 consultas"]},
     "cubre": ["RF-08", "CA-08"]},
    # Agregado en el paso 4: sin el, la matriz no veia que se quitara el recorte de espacios
    {"id": "MP-08", "tipo": "invalido", "escenario": "pregunta hecha solo de espacios",
     "peticion": {"metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "     "}},
     "esperado": {"estado": 422, "contiene": ["entrada_invalida"]},
     "cubre": ["RF-01"]},
]
