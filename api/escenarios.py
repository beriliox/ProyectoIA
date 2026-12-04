# ==============================================================================
# ARCHIVO: escenarios.py
# PROPÓSITO: Definir los casos de prueba de extremo a extremo (End-to-End).
#            Cada diccionario representa una pregunta real de usuario, el código
#            HTTP esperado, fragmentos obligatorios/prohibidos y las fuentes.
# NOTA:      Las expectativas se escribieron antes de ejecutar, según lo que el
#            asistente DEBE responder (no según lo que responde hoy).
# ==============================================================================

ESCENARIOS = [
    # --- CATEGORÍA: FRECUENTE (Lo que la mayoría de los usuarios pregunta) ---
    {
        "id": "E-01",
        "categoria": "frecuente",
        "descripcion": "como hacer una devolucion",
        "pregunta": "Como hago una devolucion?",
        "estado": 200,
        "contiene": ["devolución"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-02",
        "categoria": "frecuente",
        "descripcion": "demora de los envios",
        "pregunta": "Cuanto demoran los envios?",
        "estado": 200,
        "contiene": ["5 días hábiles"],
        "fuentes": ["manual.pdf"],
    },

    # --- CATEGORÍA: VARIANTE (La misma pregunta escrita de otra forma) ---
    {
        "id": "E-03",
        "categoria": "variante",
        "descripcion": "todo en mayusculas",
        "pregunta": "ENTREGA DE MI COMPRA",
        "estado": 200,
        "contiene": ["5 días hábiles"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-04",
        "categoria": "variante",
        "descripcion": "envio con tilde y signos",
        "pregunta": "¿Cuál es el plazo de envío?",
        "estado": 200,
        "contiene": ["5 días hábiles"],
        "fuentes": ["manual.pdf"],
    },

    # --- CATEGORÍA: COMPUESTA (Dos temas en una sola pregunta) ---
    {
        "id": "E-05",
        "categoria": "compuesta",
        "descripcion": "entrega y reembolso en la misma pregunta",
        "pregunta": "Cuanto demora la entrega y como pido un reembolso?",
        "estado": 200,
        "contiene": ["devolución", "5 días hábiles"],
        "fuentes": ["manual.pdf"],
    },

    # --- CATEGORÍA: FUERA DE ALCANCE (Debe decir que no lo sabe) ---
    {
        "id": "E-06",
        "categoria": "fuera de alcance",
        "descripcion": "medios de pago que el manual no cubre",
        "pregunta": "Aceptan pagos con criptomonedas?",
        "estado": 200,
        "contiene": ["No encuentro esa información"],
        "fuentes": [],
    },

    # --- CATEGORÍA: SIN MEZCLA (No debe arrastrar información de otro tema) ---
    {
        "id": "E-07",
        "categoria": "sin mezcla",
        "descripcion": "reembolso, sin hablar de envios",
        "pregunta": "Quiero un reembolso",
        "estado": 200,
        "contiene": ["devolución"],
        "no_contiene": ["envíos", "5 días"],
        "fuentes": ["manual.pdf"],
    },

    # --- CATEGORÍA: ERROR ESPERADO (Validación de la entrada: 422 con código estable) ---
    {
        "id": "E-08",
        "categoria": "error esperado",
        "descripcion": "pregunta de 2 caracteres",
        "pregunta": "ab",
        "estado": 422,
        "contiene": ["entrada_invalida"],
    },
    {
        "id": "E-09",
        "categoria": "error esperado",
        "descripcion": "pregunta de solo espacios",
        "pregunta": "     ",
        "estado": 422,
        "contiene": ["entrada_invalida"],
    },

    # --- CATEGORÍA: CONTROL (Pregunta nueva, con otras palabras, contra el sobreajuste) ---
    {
        "id": "E-10",
        "categoria": "control",
        "descripcion": "entrega a mi casa",
        "pregunta": "Cuanto demora la entrega a mi casa?",
        "estado": 200,
        "contiene": ["5 días hábiles"],
        "fuentes": ["manual.pdf"],
    },
]
