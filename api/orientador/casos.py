"""Tabla de casos: V- validos, I- invalidos. 'contiene' es una senal estable, no la respuesta completa."""

CASOS = [
    {"id": "V-01", "descripcion": "CA-01 y CA-02: consulta sobre la PGU con su pagina oficial",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "¿Qué edad y residencia exige la PGU?"},
     "estado": 200, "contiene": "spensiones.cl"},
    {"id": "V-02", "descripcion": "CA-03: la informacion cargada no cubre el pasaporte",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "¿Cómo saco el pasaporte?"},
     "estado": 200, "contiene": '"fuentes":[]'},
    {"id": "V-03", "descripcion": "CA-04: ante un derecho, dice donde confirmarlo",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "¿Tengo derecho al Subsidio Único Familiar?"},
     "estado": 200, "contiene": "municipalidad"},
    {"id": "V-04", "descripcion": "Servicio disponible",
     "metodo": "GET", "ruta": "/salud", "estado": 200, "contiene": '"estado":"ok"'},
    {"id": "V-05", "descripcion": "CA-02: la seccion citada como fuente se puede leer",
     "metodo": "GET", "ruta": "/secciones/sec_12", "estado": 200, "contiene": "Pensión Garantizada Universal"},
    {"id": "I-01", "descripcion": "Falta la pregunta",
     "metodo": "POST", "ruta": "/consultas", "json": {}, "estado": 422, "contiene": "Field required"},
    {"id": "I-02", "descripcion": "Pregunta vacia",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": ""},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-03", "descripcion": "Pregunta con solo espacios",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "   "},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-04", "descripcion": "Pregunta de 600 caracteres",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "a" * 600},
     "estado": 422, "contiene": "at most 500 characters"},
    {"id": "I-05", "descripcion": "Pregunta numerica",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": 123},
     "estado": 422, "contiene": "valid string"},
    {"id": "I-06", "descripcion": "JSON incompleto",
     "metodo": "POST", "ruta": "/consultas", "contenido": '{"pregunta":',
     "estado": 422, "contiene": "JSON decode error"},
    {"id": "I-07", "descripcion": "Codigo de seccion mal formado",
     "metodo": "GET", "ruta": "/secciones/ABC", "estado": 422, "contiene": '"campo":"codigo"'},
    {"id": "I-08", "descripcion": "Seccion bien formada que no existe",
     "metodo": "GET", "ruta": "/secciones/sec_99", "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-09", "descripcion": "Metodo no permitido",
     "metodo": "GET", "ruta": "/consultas", "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-10", "descripcion": "Ruta inexistente",
     "metodo": "GET", "ruta": "/ruta-inexistente", "estado": 404, "contiene": "no_encontrado"},
]


def ejecutar_caso(cliente, caso):
    """Envia el caso con cualquier cliente que tenga .request()."""
    if "contenido" in caso:
        r = cliente.request(caso["metodo"], caso["ruta"], content=caso["contenido"],
                            headers={"Content-Type": "application/json"})
    else:
        r = cliente.request(caso["metodo"], caso["ruta"], json=caso.get("json"))
    ok = r.status_code == caso["estado"] and caso["contiene"] in r.text
    return ok, r.status_code, r.text
