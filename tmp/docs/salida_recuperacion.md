# Salida de `src/recuperacion.py` (2026-11-17)

**Vector store:** `vectorstore/`, colección `asistente_social` (14 chunks de `corpus_tramites.txt`)
**Configuración:** `k=3`, modelo `gemini-3.1-flash-lite` con `temperature=0`

El prompt pide usar solo el contexto, citar con `[N]` y decir explícitamente cuando el contexto no alcanza.

## 1. ¿Dónde actualizo mi tramo de Fonasa?

| Cita | Chunk recuperado |
|---|---|
| [1] | Sección 1: los dos canales del trámite (fonasa.cl y sucursal presencial) |
| [2] | Sección 3: el cálculo es referencial y no asigna tramos |
| [3] | Sección 2: canales del Registro Social de Hogares |

**Respuesta:**

> Puedes actualizar tu tramo de Fonasa a través de los siguientes canales:
> - Sucursal virtual en fonasa.cl [1].
> - Sucursal presencial de Fonasa [1].

## 2. ¿Qué pasa si el servicio se demora en contestar?

| Cita | Chunk recuperado |
|---|---|
| [1] | Sección 7: segundo reintento, tope de 30 segundos, mensaje al agotar intentos |
| [2] | Sección 7: hasta 3 reintentos con espera creciente |
| [3] | Sección 5: aprobación humana con 30 segundos de espera |

**Respuesta:**

> Si el servicio del modelo no responde a tiempo, el asistente reintenta hasta 3 veces con una espera creciente: el primer reintento es de 2 segundos [2] y el segundo reintento es de 4 segundos [1]. La espera nunca supera los 30 segundos e incluye una pequeña variación aleatoria [1]. Si se agotan los intentos, el asistente informa que el servicio no respondió y que se intente más tarde [1].

## 3. ¿Cuál es el monto del bono de invierno? (sin respuesta en el corpus)

| Cita | Chunk recuperado |
|---|---|
| [1] | Sección 3: el cálculo es referencial |
| [2] | Sección 5: aprobación humana |
| [3] | Sección 3: cálculo del ingreso por integrante |

**Respuesta:**

> El contexto proporcionado no contiene información sobre el monto del bono de invierno.

## Citas

En las tres preguntas: `{1: 'corpus_tramites.txt', 2: 'corpus_tramites.txt', 3: 'corpus_tramites.txt'}`.

## Verificación de la actividad

| Prueba | Resultado |
|---|---|
| `citas` tiene exactamente `k` entradas (1 a 3) | ✅ |
| Ninguna cita es `"desconocida"` | ✅ |
| El prompt contiene la pregunta exacta | ✅ |
| Dos preguntas distintas traen contexto distinto | ✅ Fonasa trae las secciones 1, 3 y 2; demora trae la 7 y la 5 |
| Pregunta sin respuesta: el modelo admite no saber | ✅ No inventa un monto |
| Cita revisada a mano | ✅ En la pregunta 2, `[2]` corresponde al chunk con "Primer reintento: espera de 2 segundos" |

## Observaciones

- **Todas las citas apuntan al mismo archivo**, porque el corpus es un solo documento. La cita es válida, pero no distingue la sección. Para eso habría que agregar la sección a la metadata al indexar.
- **La búsqueda siempre devuelve `k` chunks, aunque no sirvan.** En la pregunta del bono trae tres chunks sin relación. Lo que evita la alucinación es la instrucción del prompt, no el retriever.
