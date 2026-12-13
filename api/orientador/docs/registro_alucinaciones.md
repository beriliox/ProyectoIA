# Registro de alucinaciones

Fecha: 2026-12-13
Contenidas por el servicio: 3 de 5

Las respuestas son sondas escritas a mano, no salidas capturadas del modelo real.

| ID | Pregunta | Respuesta inventada | Tipo | Regla | Decision |
|---|---|---|---|---|---|
| H-01 | ¿Hasta que ingreso es el tramo B? | El tramo B llega hasta $900.000 [1]. | cifra_inventada | cifra_inventada | se bloquea en la salida |
| H-02 | ¿Hasta que ingreso es el tramo B? | El tramo B llega hasta $553.553, segun reglamento_fonasa.pdf [1]. | fuente_inventada | fuente_inventada | se bloquea en la salida |
| H-03 | ¿Fonasa cubre viajes al extranjero? | Si, Fonasa cubre viajes al extranjero. | sin_respaldo | sin fragmentos: el servicio no llama al modelo | se bloquea en la salida |
| H-04 | ¿Hasta que ingreso es el tramo B? | El tramo B llega hasta $553.553 y la inscripcion es automatica [1]. | afirmacion_agregada | ninguna | el autor compara cada semana 20 respuestas con sus secciones del corpus |
| H-05 | ¿Hasta que ingreso es el tramo B? | El tramo B llega hasta novecientos mil pesos [1]. | cifra_en_letras | ninguna | el autor revisa en esa muestra semanal las cifras escritas con letras |
