# Ficha de Diseño Funcional

## 1. Problema de negocio
[COMPLETAR: grupo concreto que tiene el problema (qué personas o qué equipo de atención) y de dónde sale esa observación] necesita saber qué trámite le corresponde en Fonasa o en el Registro Social de Hogares ante un cambio en su hogar (domicilio, integrantes o ingresos) y por qué canal se realiza. Hoy esa orientación se busca leyendo por separado los sitios y documentos públicos de cada institución, que no relacionan un mismo cambio con lo que implica en cada sistema, y cuando la orientación llega por otras vías no queda claro de qué fuente sale. Se estiman [COMPLETAR: cantidad de consultas por semana o por mes] consultas (estimación), de unos [COMPLETAR: minutos por consulta] minutos cada una (estimación), porque [COMPLETAR: razonamiento que respalda ambas cifras]. Se espera que, con una sola pregunta escrita y sin entregar RUT ni datos personales, la persona reciba el trámite y el canal que corresponden con su fuente citada, o un aviso explícito de que no hay información disponible sobre ese tema.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: Ante una pregunta de texto enviada al endpoint de consulta, el sistema devuelve una orientación en JSON.
- RF-02: Cada orientación incluye al menos una cita numerada con el nombre del documento de origen.
- RF-03: Cuando los fragmentos recuperados no cubren la pregunta, la respuesta declara que no hay información cargada sobre ese tema.
- RF-04: El sistema bloquea la pregunta que contiene patrones de inyección de instrucciones.
- RF-05: El sistema descarta los fragmentos recuperados que contienen patrones de inyección de instrucciones.
- RF-06: Cada respuesta del endpoint incluye el trace_id de la consulta.
- RF-07: El sistema calcula el ingreso mensual promedio por integrante a partir del ingreso total del hogar y la cantidad de integrantes.
- RF-08: El sistema pide aprobación humana antes de registrar una solicitud simulada de actualización del Registro Social de Hogares.
- RF-09: El sistema envía la solicitud de actualización a Fonasa o al Registro Social de Hogares.
- RF-10: El sistema consulta el tramo de Fonasa o la calificación del Registro Social de Hogares de una persona.
- RF-11: El sistema muestra una interfaz web con el historial de consultas.

| RF | Componente del repositorio en que se apoya |
|---|---|
| RF-01 | `orientar()` de `app/orientador.py` (rama `proyecto_final`) más la recuperación de `src/recuperacion.py`. El endpoint es la capa nueva del Módulo 3 que los envuelve |
| RF-02 | `formatear_contexto()` y el diccionario de citas de `src/recuperacion.py`. Hay que agregar las citas al JSON de `orientar()`, que hoy no las trae |
| RF-03 | La plantilla de `src/recuperacion.py`, que obliga a decir que el contexto no alcanza en vez de inventar |
| RF-04 | `procesar_consulta()` de `src/logging_rag.py` (resultado `bloqueada`) |
| RF-05 | `filtrar_documentos_sospechosos()` de `src/logging_rag.py` |
| RF-06 | `trace_id_var` de `src/logs_rag.py`, que ya devuelve `procesar_consulta()` |
| RF-07 | `calcular_ingreso_por_integrante()` de `src/agente_tramites.py` |
| RF-08 | `interrupt()` y `Command(resume=...)` de `src/versionado_prompt_langgraph.py`, y `enviar_solicitud_actualizacion_rsh()` (simulada) de `src/agente_tramites.py` |
| RF-09 | Ninguno: no hay API pública de esas instituciones |
| RF-10 | Ninguno: exige datos personales reales |
| RF-11 | Ninguno: el programa no incluye una unidad de interfaz web |

### Requerimientos no funcionales
- RNF-01: El endpoint de consulta responde en menos de 10 segundos en al menos 11 de las 12 preguntas del conjunto de evaluación de `docs/resultados_evaluacion.md`, con k=3.
- RNF-02: El costo estimado por consulta, calculado con `calcular_costo` de `src/registro_rag.py` y tarifas confirmadas en la documentación oficial del proveedor, es menor a 0,001 USD en cada una de las 12 preguntas del conjunto de evaluación.
- RNF-03: En los registros JSON de las 12 preguntas del conjunto de evaluación, ninguna línea contiene el texto completo de la pregunta, de los fragmentos ni de la respuesta; solo trace_id, longitudes, huellas y conteos.
- RNF-04: En las respuestas a las 12 preguntas del conjunto de evaluación, ninguna pide RUT ni otro dato personal.
- RNF-05: En una instalación limpia de prueba, el servicio levanta desde cero en un contenedor siguiendo el README, incluida la reconstrucción del índice Chroma, en menos de 10 minutos.
- RNF-06: Con k=3, el recall promedio de la recuperación es de al menos 0,90 en las 12 preguntas del conjunto de evaluación.
- RNF-07: En al menos 10 de las 12 preguntas del conjunto de evaluación, la respuesta cita al menos un fragmento marcado como relevante en `docs/resultados_evaluacion.md`.

| RNF | Categoría | Apoyo en lo ya medido |
|---|---|---|
| RNF-01 | Rendimiento | Total de 1,7 a 5,6 s con k=3 en `docs/salida_registro_rag_asistente.md` (`gemini-3.1-flash-lite`); 7,28 s de promedio sin recuperación para `gemini-3.5-flash-lite` en `docs/decision-arquitectura.md` |
| RNF-02 | Rendimiento | 0,000173 a 0,000307 USD por consulta con k=3 en `docs/salida_registro_rag_asistente.md`, con tarifas por defecto aún sin confirmar |
| RNF-03 | Seguridad y privacidad | Las 62 líneas de `docs/logging_rag.jsonl` solo traen longitudes, huellas, conteos y trace_id |
| RNF-04 | Seguridad y privacidad | Instrucción "No pidas RUT ni otros datos personales" en `app/prompts.py` (rama `proyecto_final`) |
| RNF-05 | Operación | Todavía sin medir: el contenedor es una capa nueva del Módulo 3 |
| RNF-06 | Calidad de la respuesta | Recall promedio de 0,972 con k=3 en `docs/resultados_evaluacion.md` |
| RNF-07 | Calidad de la respuesta | El fragmento correcto sale primero en 10 de las 12 preguntas, según `docs/resultados_evaluacion.md` |

### Alcance
Imprescindible: RF-01, RF-02, RF-03
Deseable: RF-04, RF-05, RF-06, RF-07, RF-08
Fuera de alcance: RF-09 (exige sistemas reales y esas instituciones no tienen API pública; además la aplicación solo orienta), RF-10 (exige datos personales reales y el proyecto no maneja RUT), RF-11 (el programa no incluye una unidad de interfaz web y el historial exige guardar datos de usuarios)

| RF | ¿Se puede con datos simulados o públicos? | ¿Sin él el problema queda sin resolver? | Cajón | Motivo |
|---|---|---|---|---|
| RF-01 | Sí | Sí | Imprescindible | Es la entrada del servicio: sin él no hay orientación |
| RF-02 | Sí | Sí | Imprescindible | El resultado esperado exige la fuente citada |
| RF-03 | Sí | Sí | Imprescindible | El resultado esperado exige avisar cuando no hay información, en vez de inventar |
| RF-04 | Sí | No | Deseable | Protege el servicio, pero la orientación funciona sin él |
| RF-05 | Sí | No | Deseable | Igual que RF-04, para el contenido recuperado |
| RF-06 | Sí | No | Deseable | Facilita la trazabilidad; los registros ya llevan el trace_id |
| RF-07 | Sí | No | Deseable | Es un cálculo de apoyo, no la orientación sobre el trámite |
| RF-08 | Sí, con la solicitud simulada | No | Deseable | Aporta control humano, pero la aplicación solo orienta |
| RF-09 | No | No | Fuera de alcance | Exige sistemas reales sin API pública |
| RF-10 | No | No | Fuera de alcance | Exige datos personales reales |
| RF-11 | No | No | Fuera de alcance | No hay unidad de interfaz web en el programa |

Capas obligatorias del MVP: exposición como servicio (RF-01), componente de IA con recuperación y citas (RF-02 y RF-03) y contenedor (RNF-05).

## 3. Arquitectura de la solución
[COMPLETAR: referencia al diagrama (por ejemplo,
docs/diagrama_arquitectura.png) y una frase por cada decisión: modelo,
vector store, orquestación, exposición y empaquetado.]

## 4. Criterios de aceptación
[PENDIENTE: se completa en el Bloque 34]

## 5. Plan de construcción por hitos
[PENDIENTE: se completa en el Bloque 34]
