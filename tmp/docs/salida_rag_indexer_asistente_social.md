# Salida de `src/rag_indexer_asistente_social.py` (2026-11-17)

**Vector store:** `vectorstore/`, colección `asistente_social`
**Corpus:** `corpus_tramites.txt`, partido completo con `chunk_size=300` y `chunk_overlap=45`
**Ids:** `doc_0` … `doc_13`, según la posición del chunk en el corpus

## Inventario de chunks en Chroma (Total: 14)

Todos los chunks tienen la metadata `{'fuente': 'corpus_tramites.txt', 'fecha': '2026-11-17'}`. Chroma no garantiza el orden de las claves, por eso en la consola aparecen en distinto orden.

| # | ID | Sección | Contenido |
|---|---|---|---|
| 1 | `doc_0` | Título del manual | # Manual del Asistente de Orientación Ciudadana - Fonasa y Registro Social de Hogares |
| 2 | `doc_1` | 1. Actualización del Tramo de Fonasa | ## 1. Actualización del Tramo de Fonasa El asistente orienta sobre un único trámite de Fonasa: actua... |
| 3 | `doc_2` | 2. Actualización del Registro Social de Hogares | ## 2. Actualización del Registro Social de Hogares El asistente orienta sobre la actualización de lo... |
| 4 | `doc_3` | 3. Cálculo del Ingreso por Integrante | ## 3. Cálculo del Ingreso por Integrante El asistente calcula el ingreso mensual promedio por integr... |
| 5 | `doc_4` | 3. Cálculo del Ingreso por Integrante | - Ambos valores deben ser mayores que cero. - El cálculo es solo referencial: no asigna tramos de Fo... |
| 6 | `doc_5` | 4. Notas sobre el Grupo Familiar | ## 4. Notas sobre el Grupo Familiar El asistente puede guardar una nota breve sobre el grupo familia... |
| 7 | `doc_6` | 4. Notas sobre el Grupo Familiar | - La nota no puede contener RUT ni datos personales. |
| 8 | `doc_7` | 5. Solicitudes de Actualización del Registro Social de Hogares | ## 5. Solicitudes de Actualización del Registro Social de Hogares En esta versión, el envío de una s... |
| 9 | `doc_8` | 5. Solicitudes de Actualización del Registro Social de Hogares | - Cambio en los ingresos del hogar. Cada envío requiere aprobación humana en consola, respondiendo s... |
| 10 | `doc_9` | 6. Privacidad y Registro de Interacciones | ## 6. Privacidad y Registro de Interacciones El asistente solo orienta sobre Fonasa y el Registro So... |
| 11 | `doc_10` | 6. Privacidad y Registro de Interacciones | - No inventa trámites, montos ni tramos. - Cada interacción queda registrada en una traza con las he... |
| 12 | `doc_11` | 7. Reintentos ante Fallas del Servicio | ## 7. Reintentos ante Fallas del Servicio Cuando el servicio del modelo no responde a tiempo, el asi... |
| 13 | `doc_12` | 7. Reintentos ante Fallas del Servicio | - Segundo reintento: espera de 4 segundos. - La espera nunca supera los 30 segundos e incluye una pe... |
| 14 | `doc_13` | 8. Costo de las Consultas al Modelo | ## 8. Costo de las Consultas al Modelo El costo de cada consulta al modelo se estima a partir de la ... |

## Observaciones

- **Sin duplicados.** Son 14 chunks, todos con id explícito `doc_N`.
- **8 secciones, 14 chunks.** `doc_0` es solo el título del manual, porque ahora se parte el archivo completo. Las secciones 1, 2 y 8 caben en un chunk cada una; las secciones 3 a 7 se parten en dos.
- **El chunk del título (`doc_0`) casi no aporta contenido.** Aun así puede ocupar un lugar del top-k: en la evaluación aparece como tercer resultado de "¿En qué sitio actualizo los datos de mi hogar en el registro social?".
- **Overlap visible.** `doc_10` repite "No inventa trámites, montos ni tramos", que también está al final de `doc_9`, y `doc_12` repite "Segundo reintento: espera de 4 segundos", que está al final de `doc_11`.
- **Los ids dependen del orden.** Si se agrega o cambia texto en `corpus_tramites.txt`, los números se corren y hay que revisar las etiquetas de `src/evaluacion_recuperacion.py`.
