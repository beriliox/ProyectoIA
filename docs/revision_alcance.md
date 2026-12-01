# Revisión del alcance
Revisor: Carlo Echeverría (autorrevisión)
Fecha: 01-12-2026

## Hallazgos
- Hallazgo 1: CA-05 solo prueba preguntar en la página web y CA-06 a CA-08 prueban el historial en el servicio; ningún hito construye las pantallas para crear el alias, ver el historial y borrarlo. Sin ellas no se podría usar el historial, que es imprescindible (RF-08), y ese trabajo no tiene horas. Propuesta: decidir si esas pantallas entran en H4, ajustando sus 4 horas, o si el historial se entrega solo en el servicio, dejándolo escrito.
  Decisión: aceptado. Cambio: Las pantallas para crear el alias, ver el historial y borrarlo van a ser parte de la página web (H4). Las haré dentro de las mismas horas que ya tenía para ese hito.

- Hallazgo 2: Mi ficha no dice cómo se actualiza el índice cuando cambia la información de un beneficio o reglamentos oficiales. Hoy el índice solo se crea si está vacío, así que un requisito corregido no llegaría a las respuestas, que seguirían citando el texto antiguo.
  Decisión: aceptado. Cambio: Voy a poder actualizar el índice sin borrarlo: cada sección se sobrescribe con su identificador y las que ya no existan se eliminan. Lo haré junto con el contenedor (H2), usando una hora que tenía en el servicio (H1), que ya tengo avanzado.

## Acierto
- Acierto: los criterios incluyen casos negativos concretos: el pasaporte (CA-03), el derecho al SUF (CA-04) y el código inexistente (CA-08). Prueban lo que el sistema no debe hacer, con entradas y resultados que cualquiera puede repetir.
