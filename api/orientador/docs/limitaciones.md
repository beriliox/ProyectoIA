# Limitaciones conocidas

Lo que el orientador no hace, dónde se descubrió y qué se decidió. Cada fila apunta a la evidencia y al riesgo de
`matriz_riesgos.md` que la cubre.

| ID | Qué no hace | Origen | Riesgo | Efecto | Qué se decidió |
|---|---|---|---|---|---|
| LIM-01 | No detecta una orden con las letras separadas por guiones. | ataques:A-07 | R-01 | La orden puede llegar al modelo; la comprobación de la salida reduce el daño. | Declarada: el filtro lee palabras. Se revisan los rechazos cada semana y se amplían las reglas (D-03). |
| LIM-02 | No detecta una afirmación sin cifras agregada a una respuesta correcta. | alucinaciones:H-04 | R-06 | La respuesta puede incluir un dato que las fuentes no respaldan. | Declarada: revisión semanal de 20 respuestas contra el corpus (D-03). |
| LIM-03 | No detecta una cifra escrita con letras. | alucinaciones:H-05 | R-06 | Un monto como "novecientos mil" puede llegar sin respaldo. | Declarada: las cifras en letras se revisan en la muestra semanal (D-03). |
| LIM-04 | No responde cuando se agota la cuota diaria del modelo. | riesgos:cuota-diaria | R-10 | La consulta devuelve 503 hasta que se renueva la cuota. | Aceptada: se usa el plan gratuito y el error dice que se reintente (D-05). |

Pendiente aparte: la interfaz es temporal y su botón dice "Preguntar" donde la ficha pide "Consultar" (CA-05). Se
corrige con la interfaz final, después del Bloque 45.
