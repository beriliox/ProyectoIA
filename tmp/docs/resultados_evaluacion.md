# Resultados de evaluación de la recuperación (2026-11-17 15:07)

**Configuración:** `k=3`, `chunk_size=300`, `chunk_overlap=45`, `coleccion=asistente_social`
**Índice:** 14 chunks de `corpus_tramites.txt`, ids `doc_0` … `doc_13`

| Pregunta | Precisión | Recall | F1 | Ids recuperados | Ids relevantes |
|---|---|---|---|---|---|
| ¿Dónde actualizo mi tramo de Fonasa? | 0.33 | 1.00 | 0.50 | `doc_1`, `doc_4`, `doc_2` | `doc_1` |
| ¿En qué sitio actualizo los datos de mi hogar en el registro social? | 0.33 | 1.00 | 0.50 | `doc_2`, `doc_7`, `doc_0` | `doc_2` |
| Somos cinco en la casa, ¿cómo se saca lo que gana cada uno? | 0.33 | 1.00 | 0.50 | `doc_3`, `doc_4`, `doc_7` | `doc_3` |
| ¿El asistente me dice en qué tramo quedo? | 0.67 | 0.67 | 0.67 | `doc_1`, `doc_10`, `doc_9` | `doc_4`, `doc_9`, `doc_10` |
| ¿Puedo corregir algo que anoté sobre mi familia? | 0.33 | 1.00 | 0.50 | `doc_5`, `doc_7`, `doc_6` | `doc_5` |
| ¿Puedo poner mi RUT en una nota? | 0.67 | 1.00 | 0.80 | `doc_6`, `doc_5`, `doc_9` | `doc_6`, `doc_9` |
| ¿Por qué motivos puedo pedir que actualicen mi registro social? | 0.67 | 1.00 | 0.80 | `doc_7`, `doc_2`, `doc_8` | `doc_7`, `doc_8` |
| ¿Quién tiene que autorizar el envío de una solicitud? | 0.33 | 1.00 | 0.50 | `doc_8`, `doc_7`, `doc_6` | `doc_8` |
| ¿Puedo mandar dos veces la misma solicitud? | 0.33 | 1.00 | 0.50 | `doc_8`, `doc_12`, `doc_7` | `doc_8` |
| ¿Qué pasa si el servicio se demora en contestar? | 0.67 | 1.00 | 0.80 | `doc_12`, `doc_11`, `doc_8` | `doc_11`, `doc_12` |
| ¿Cuánto cuesta cada consulta al modelo? | 0.33 | 1.00 | 0.50 | `doc_13`, `doc_11`, `doc_4` | `doc_13` |
| ¿Queda registro de lo que pregunto? | 0.33 | 1.00 | 0.50 | `doc_9`, `doc_10`, `doc_6` | `doc_10` |

**Promedio:** precisión **0.444**, recall **0.972**, F1 **0.59**

## Observaciones

- **El chunk correcto sale primero en 10 de las 12 preguntas.** La precisión es baja porque la mayoría tiene un solo chunk relevante y `k=3`: aunque el retriever acierte, el máximo posible es 0.33.
- **Única pregunta con recall menor a 1:** "¿El asistente me dice en qué tramo quedo?" (0.67). Trae la sección de Fonasa (`doc_1`) en vez de `doc_4`, que es el chunk que dice que el cálculo no asigna tramos.
- **"¿Queda registro de lo que pregunto?"** recupera `doc_10`, el chunk con la traza, pero en segundo lugar. Primero sale `doc_9`, el inicio de la misma sección de privacidad.
- **`doc_0` (solo el título del manual) aparece** como tercer resultado en la pregunta del registro social y ocupa un lugar sin aportar contenido.

## Pruebas de la actividad (2026-11-17, sin sobrescribir `resultados_evaluacion.txt`)

| Prueba | Resultado |
|---|---|
| 1. Dos corridas sin cambios dan lo mismo | ✅ Con `k=3` se repiten los mismos ids en las 12 preguntas y el mismo promedio (0.444 / 0.972) |
| 2. Con `k=5` aparece el trade-off | ✅ Precisión 0.444 → **0.283**, recall 0.972 → **1.000**, F1 0.59 → **0.43** |
| 3. Resultado guardado | ✅ `docs/resultados_evaluacion.txt`, con fecha y configuración |
| Valores entre 0 y 1, sin recall 0.0 | ✅ |
| Recall promedio ≥ precisión promedio | ✅ |

Con `k=5`, la pregunta del tramo recupera también `doc_4` y el recall llega a 1. Pero cada pregunta trae dos chunks más que no sirven, y el F1 baja. **`k=3` sigue siendo la mejor configuración.**

## Comparación con corridas anteriores

| Corrida | Índice | Precisión | Recall | F1 |
|---|---|---|---|---|
| 14:20 | corpus anterior, 10 chunks | 0.45 | 1.00 | 0.60 |
| 14:39 | corpus anterior duplicado, 20 chunks | 0.39 | 0.92 | 0.53 |
| 15:07 | corpus nuevo en formato de manual, 14 chunks | 0.444 | 0.972 | 0.59 |

La corrida de las 14:39 no sirve como referencia: el índice tenía cada chunk dos veces.
