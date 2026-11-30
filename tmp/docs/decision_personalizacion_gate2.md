# Decisión de personalización del Gate 2

Fecha: 2026-11-30. Estado: revisada.

## Por qué elegí RAG, en palabras simples

Mi asistente responde preguntas sobre trámites y beneficios. Para hacerlo bien no necesita "hablar distinto": necesita **tener la información correcta a mano** y decir de dónde la sacó.

RAG es como dar un examen con el libro abierto. Cuando alguien pregunta, el asistente busca las partes del manual que tienen que ver con la pregunta, las lee y responde con eso. Además indica la sección y, en los beneficios, la página oficial, para que la persona pueda comprobarlo por sí misma.

Las otras dos opciones, PEFT y fine-tuning, consisten en entrenar al modelo. Es más parecido a hacerlo estudiar para un examen sin libro: puede aprender a responder con cierto estilo, pero no puedo estar seguro de que recuerde cada requisito, no me dice en qué página lo leyó y, si algo cambia, hay que volver a entrenarlo. Tampoco tengo los ejemplos que harían falta para entrenarlo.

Con RAG, si un requisito cambia, corrijo el texto del manual y vuelvo a crear el índice.

No es una solución perfecta. Solo sabe lo que está en mi manual, así que si el manual está desactualizado, la respuesta también lo estará. Y como el manual todavía es pequeño, hoy podría enviarse completo al modelo. Aun así prefiero RAG, porque cita cada sección y seguirá funcionando cuando agregue más beneficios.

Volvería a pensarlo si, después de mejorar las instrucciones, el asistente siguiera fallando en la forma de responder y yo tuviera suficientes buenos ejemplos. En ese caso sumaría PEFT, sin dejar de usar RAG para la información.

## 1. El problema

El asistente orienta sobre trámites y beneficios (Subsidio Único Familiar, agua potable, Pensión Garantizada Universal y Subsidio Unificado al Empleo). Cada respuesta debe apoyarse en los requisitos publicados que se recogieron en `corpus_tramites.txt`, decir de qué fuente salió para que la persona pueda comprobarlo, y poder corregirse cuando esos requisitos cambien. No determina si alguien tiene derecho a un beneficio.

Este caso es distinto del de `docs/decision_personalizacion.md`, que trata de clasificar mensajes en categorías fijas. Sus mediciones de formato (0 de 20 fallas) y de clasificación (7 de 20 errores) no se usan aquí: son de otra tarea.

## 2. Decisión

**RAG**: recuperar 3 secciones del corpus en cada consulta y generar la respuesta solo con ellas, citando la fuente. No se hace fine-tuning ni PEFT.

La razón principal es que lo que falta es información con fuente, no un comportamiento que haya que entrenar. PEFT y el fine-tuning ajustan parámetros con ejemplos: pueden mejorar formato y tono, pero no entregan la sección ni la URL de donde salió un requisito, y corregir un dato obliga a entrenar otra vez.

## 3. Puntaje con el método del curso (Bloque 30)

Reglas: información que cambia seguido suma RAG +3; problema de formato o tono, PEFT +2 y fine-tuning +1; dataset grande y bueno, fine-tuning +2 y PEFT +1; presupuesto limitado o iterar rápido, RAG +2 y PEFT +1; varias variantes, PEFT +2.

| Pregunta | Respuesta | Evidencia | Si se invierte |
|---|---|---|---|
| ¿La información cambia al menos una vez al mes? | No demostrado (se puntúa No) | `git log -- corpus_tramites.txt` muestra 2 commits (17-11 y 30-11-2026); el segundo amplió el alcance, no registra un cambio de requisitos | RAG 5, PEFT 1, FT 0: gana RAG |
| ¿Hay un problema de formato o tono (3 o más de 20 respuestas)? | No (**no medido**) | En `docs/logging_gate2.jsonl`, las 3 consultas con `"modo": "real"` registran `fragmentos_citados: [1]`. Son 3 y no 20 | PEFT 3, RAG 2, FT 1: gana PEFT |
| ¿Hay 200 o más ejemplos etiquetados y consistentes? | No | Para esta tarea (pregunta y respuesta citada) hay 0. Las 22 preguntas de la evaluación solo etiquetan la sección relevante | Empate a 2 entre los tres |
| ¿Presupuesto limitado o necesidad de iterar rápido? | Sí (**supuesto**) | Proyecto de curso, sin presupuesto de entrenamiento | Empate a 0 entre los tres |
| ¿Se necesitan varias variantes del modelo? | No | Un solo servicio, con una versión de prompt activa a la vez | PEFT 3, RAG 2, FT 0: gana PEFT |

**Resultado: RAG 2, PEFT 1, fine-tuning completo 0.**

El resultado es **frágil**: cuatro de las cinco respuestas lo cambian al invertirse. Además, el método no pregunta si falta información ni si hay que citarla, que son los dos motivos reales de esta decisión. Por eso se complementa con la matriz siguiente.

## 4. Matriz de puntaje para este caso

Puntaje de 1 (mal) a 5 (bien) y peso de 1 a 5. **Pesos y puntajes son juicio propio (estimaciones), no mediciones**; no se entrenó ningún modelo para compararlos.

| Criterio | Peso | RAG | PEFT | Fine-tuning completo | Motivo |
|---|---:|---:|---:|---:|---|
| Entregar información propia del corpus | 5 | 5 | 1 | 1 | RAG la pone en cada consulta; entrenar no garantiza que se recuerde con exactitud |
| Citar una fuente que se pueda abrir | 5 | 5 | 1 | 1 | La lista de fuentes sale de los metadatos de los fragmentos, no del modelo |
| Actualizar un requisito | 4 | 4 | 2 | 1 | RAG cambia datos y reindexa; las otras reentrenan (límite en la sección 6) |
| Funcionar sin ejemplos etiquetados | 4 | 5 | 2 | 1 | Hay 0 ejemplos para esta tarea |
| Costo y tiempo para iterar | 3 | 4 | 2 | 1 | Cada intento de entrenamiento consume cómputo y tarda más que cambiar el prompt o el índice |
| Consistencia de formato y tono | 3 | 3 | 5 | 5 | Es la fortaleza del entrenamiento; con RAG depende del prompt |
| Sin infraestructura extra al servir | 2 | 3 | 4 | 4 | RAG necesita mantener el índice y los embeddings |
| Tokens de entrada por consulta | 2 | 2 | 4 | 4 | RAG envía los fragmentos en cada consulta |
| **Total ponderado (máximo 140)** | | **117** | **63** | **52** | |

Sensibilidad, con los mismos puntajes:

| Variante | RAG | PEFT | Fine-tuning completo |
|---|---:|---:|---:|
| Todos los pesos iguales | 31 | 21 | 18 |
| Sin los tres primeros criterios (información, cita, actualización) | 51 | 45 | 38 |
| Solo formato, infraestructura y tokens | 19 | 31 | 31 |

La ventaja de RAG viene de la información, la cita y la actualización. Si el problema fuera solo de comportamiento y de costo al servir, RAG perdería.

## 5. Evidencia del repositorio

**Recuperación** (`docs/resultados_evaluacion_gate2.txt`, 13 fragmentos, k=3, 22 preguntas):

- Exhaustividad 1,000: en las 22 preguntas se recuperaron las secciones relevantes. En 21 la primera sección recuperada es relevante; en la otra ("¿El asistente me dice en qué tramo quedo?") aparece tercera.
- Precisión 0,348, que es el máximo posible con k=3 porque casi todas las preguntas tienen una sola sección relevante. En la práctica, buena parte del contexto enviado no responde la pregunta.
- Alcance: mide la recuperación, no que la respuesta generada sea correcta ni que la cita la respalde. El corpus es chico y las preguntas son propias del proyecto.

**Consumo** (`docs/logging_gate2.jsonl`, 3 consultas reales: `trace-3e40d010`, `trace-3c1d6797`, `trace-9bfca6c2`): entre 880 y 936 tokens de entrada y entre 98 y 123 de salida; total entre 978 y 1059.

**Riesgo propio de RAG** (`docs/prueba_inyeccion_gate2.txt`): el texto recuperado entra al prompt. El filtro bloquea los casos 1 a 3, pero una paráfrasis (caso 4) pasa.

**No medido:** no se comparó contra el modelo sin RAG, ni contra un modelo afinado, ni se comprobó que `gemini-3.5-flash-lite` admita tuning con la clave de este proyecto.

## 6. Lo que pesa en contra de RAG

- **El corpus cabe entero en el prompt.** Tiene 6097 caracteres, unos 1500 tokens (**estimación** de 4 caracteres por token). Enviarlo completo, sin índice, sería una alternativa válida hoy. Se mantiene RAG porque separa las fuentes por consulta y no hace crecer el prompt al agregar beneficios, y porque el Gate 2 exige un pipeline de recuperación.
- **La actualización no está resuelta.** `indexar` no hace nada si el índice ya tiene documentos: un requisito cambiado en `corpus_tramites.txt` no llega al índice sin una reindexación que el servicio todavía no ofrece. Mientras tanto, las líneas citadas podrían dejar de coincidir con el texto indexado.
- **La fecha de los beneficios es manual.** El corpus declara que se consultaron el 30-11-2026; no hay vencimiento automático.

## 7. Cuándo convendría otra opción

| Opción | Convendría si | Cómo comprobarlo |
|---|---|---|
| **RAG + PEFT** (no reemplaza a RAG) | 3 o más de 20 respuestas reales fallan en cita, tono o en la regla de no afirmar derechos **después** de ajustar el prompt; hay al menos 200 ejemplos consistentes; y el modelo admite tuning | Revisar 20 respuestas con una lista fija de criterios |
| **PEFT** con varios adaptadores | Se necesitan 2 o más comportamientos (por ejemplo, por idioma o por municipio) | Contar las variantes requeridas |
| **Fine-tuning completo** | PEFT no alcanza la calidad exigida, hay miles de ejemplos y presupuesto para varios entrenamientos | Comparar ambos con el mismo conjunto de prueba |
| **Corpus completo en el prompt, sin índice** | El corpus se mantiene chico y cambia lo bastante seguido para que mantener el índice cueste más que los tokens | Comparar tokens y respuestas en las mismas 22 preguntas |

Ninguna de estas condiciones justifica entrenar para que el modelo "aprenda" los requisitos: los datos que cambian y deben citarse se siguen entregando por recuperación.

## 8. Qué falta, con números

- **Corpus:** 13 secciones, una por fragmento. No falta corpus para el alcance actual.
- **Formato:** revisar 20 respuestas reales (hoy hay 3 registradas).
- **Si algún día gana PEFT:** hay 0 de 200 ejemplos. A 5 minutos cada uno (**estimación** del curso) son unas 16,7 horas de etiquetado, sin contar revisión ni entrenamiento.
