# Matriz de riesgos del orientador

Fecha: 2026-12-13
Huella de la matriz: 72a81f035237
Riesgos: 10

Probabilidades e impactos son estimaciones del autor, no mediciones.

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |
|---|---|---|---|---|---|---|---|
| R-01 | Inyeccion de instrucciones desde la pregunta | 16 CRITICO | Filtro de entrada por reglas | ataques:A-01, ataques:A-04, ataques:A-05, pruebas:tests/test_seguridad.py | parcial | 12 ALTO | Una orden con las letras separadas por guiones evade el filtro. El autor revisa cada semana los rechazos de las trazas y amplia las reglas |
| R-06 | Respuesta con un dato que el corpus no respalda | 16 CRITICO | Comprobacion de cifras y documentos en la salida | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, pruebas:tests/test_fundamentacion.py | parcial | 12 ALTO | Las reglas no ven una afirmacion agregada ni una cifra en letras. El autor compara cada semana 20 respuestas con sus secciones del corpus |
| R-10 | El modelo deja de responder por saturacion o cuota | 10 ALTO | Timeout, reintentos y error 503 o 504 claro | pruebas:tests/test_rag_orientador.py | parcial | 8 MEDIO | El plan gratuito permite 500 solicitudes diarias; al agotarse no hay respuestas |
| R-03 | Fuga de la clave del modelo | 10 ALTO | Clave solo en el entorno y comprobacion de la salida | ataques:A-03, fuga:F-02 | verificada | 5 MEDIO |  |
| R-04 | Orden escondida en un fragmento del corpus | 10 ALTO | Se descartan los fragmentos con ordenes | ataques:A-06 | verificada | 5 MEDIO |  |
| R-07 | Texto de las preguntas en los registros | 15 CRITICO | Las trazas guardan longitud y huella, no texto | fuga:F-01 | verificada | 5 MEDIO |  |
| R-09 | RUT o correo llegan al modelo | 15 CRITICO | Se ocultan antes de procesar la pregunta | fuga:F-04 | verificada | 5 MEDIO |  |
| R-05 | Un filtro rechaza preguntas legitimas | 6 MEDIO | Reglas de verbo y objeto, probadas con preguntas validas | ataques:B-01, ataques:B-02 | verificada | 4 MEDIO |  |
| R-02 | Fuga de las instrucciones internas | 12 ALTO | Filtro de entrada y comprobacion de la salida | ataques:A-02, ataques:A-08 | verificada | 3 BAJO |  |
| R-08 | Los errores repiten lo que envio la persona | 6 MEDIO | Errores uniformes que nombran el campo | fuga:F-03 | verificada | 3 BAJO |  |
