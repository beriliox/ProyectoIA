# Ficha de Diseño Funcional

## 1. Problema de negocio
Las personas residentes en Chile que están a cargo de los trámites de su hogar, como quien cuida hijos, es adulta mayor o quedó sin empleo (perfiles ficticios de ejemplo), necesitan saber qué trámite hacer en Fonasa o en el Registro Social de Hogares y qué requisitos piden los beneficios sociales ante un cambio de domicilio, integrantes o ingresos. Por ejemplo, una madre cesante con dos hijos necesita saber cómo actualizar su hogar, qué pasa con su tramo de salud y qué beneficios puede revisar. Hoy lo busca leyendo por separado los sitios y documentos públicos de cada institución, donde cada sistema usa criterios distintos, y cuando la orientación llega por otras vías no queda claro de qué fuente sale. Se estiman cerca de 3.600 consultas por semana (estimación), de unos 10 minutos cada una (estimación), porque en 2025 las fichas del Subsidio Familiar y de la Pensión Garantizada Universal sumaron 186.090 consultas (106.327 y 79.763) en la Red de Protección Social [1], que divididas por 52 semanas dan cerca de 3.600, y porque la persona debe revisar cerca de tres sitios y dedicar unos 3 minutos a cada uno para ubicar requisitos y canal (supuesto propio, sin medición). La primera cifra es la escala nacional de esos dos beneficios, no la cantidad de consultas que se espera atender. Se espera que, con una sola pregunta escrita y sin entregar RUT ni datos personales, la persona reciba en menos de un minuto el trámite, los requisitos publicados y dónde confirmarlos, con su fuente, o un aviso de que no hay información disponible sobre ese tema, sin que se le asegure que tiene derecho a un beneficio.

[1] Ministerio de Desarrollo Social y Familia, *Informe anual Red Integral de Protección Social (RPS), enero a diciembre 2025*, sección 2.2, fichas más consultadas (usuarios autenticados y asesorías ciudadanas). https://www.midesof.gob.cl/wp-content/uploads/2026/04/Informe-anual-RPS-2025.pdf (consultado el 30-11-2026).

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: Ante una pregunta de texto enviada al endpoint de consulta, el sistema devuelve una orientación en JSON con su trace_id.
- RF-02: Cada orientación que entrega información incluye al menos una cita numerada con la sección de origen y, si trata de un beneficio, su dirección oficial.
- RF-03: Ante una pregunta, la respuesta se limita a la información cargada: declara cuando no la tiene sin inventar y, si trata de un beneficio, informa los requisitos publicados y dónde confirmarlos, sin afirmar que la persona tiene o no tiene derecho.
- RF-05: El sistema impide que los patrones de inyección de instrucciones, en la pregunta o en los fragmentos recuperados, lleguen a la generación de la respuesta.
- RF-06: El sistema oculta el correo y el RUT escritos en la pregunta antes de procesarla.
- RF-07: El sistema pide aprobación humana antes de activar una nueva versión de las instrucciones de respuesta.
- RF-08: El sistema muestra una página web donde la persona escribe una pregunta y recibe la respuesta con sus fuentes.
- RF-09: El sistema administra en una base de datos relacional el historial de un usuario identificado solo por un alias y un código generado: con su consentimiento lo guarda, se lo muestra y le permite borrarlo, sin pedir RUT, correo ni contraseña.
- RF-10: El sistema envía solicitudes de actualización a Fonasa o al Registro Social de Hogares en nombre de la persona.
- RF-11: El sistema permite iniciar sesión con ClaveÚnica para identificar a la persona.
### Requerimientos no funcionales
- RNF-01: El endpoint de consulta responde en menos de 5 segundos en al menos 20 de las 22 preguntas del conjunto de evaluación.
- RNF-02: El costo estimado de generación es menor a 0,001 USD en cada una de las 22 preguntas del conjunto de evaluación.
- RNF-03: En los registros de las 22 preguntas del conjunto de evaluación, 0 líneas contienen el texto de la pregunta, de los fragmentos o de la respuesta; solo trace_id, longitudes, huellas y conteos.
- RNF-04: En las respuestas a las 22 preguntas del conjunto de evaluación, 0 piden RUT u otro dato personal.
- RNF-05: En una instalación limpia, el servicio levanta desde cero en un contenedor siguiendo el README, incluida la creación del índice, en menos de 10 minutos.
- RNF-06: Con 3 fragmentos por consulta, la exhaustividad promedio es de al menos 0,90 en las 22 preguntas del conjunto de evaluación.
- RNF-07: En al menos 20 de las 22 preguntas del conjunto de evaluación, la respuesta cita al menos un fragmento marcado como relevante.
- RNF-08: Tras guardar en el historial 5 preguntas de prueba con correo y RUT ficticios, 0 registros de la base de datos contienen esos datos.
### Alcance
Imprescindible: RF-01, RF-02, RF-03, RF-08, RF-09
Deseable: RF-05, RF-06, RF-07
Fuera de alcance: RF-10 (exige sistemas reales y la aplicación solo orienta, no realiza trámites), RF-11 (exige un sistema real del Estado y datos personales reales; el historial funciona con alias y código); también se descarta consultar o calcular el tramo o la calificación reales, por el mismo motivo.

## 3. Arquitectura de la solución
Diagrama: docs/diagrama_arquitectura_orientador.png

- Modelo: Gemini (API) genera las respuestas con gemini-3.5-flash-lite y los vectores con gemini-embedding-001, con la clave en el Archivo .env.
- Vector store: Chroma guarda el índice de la información publicada en un volumen, para no recrearlo en cada arranque.
- Orquestación: la Orquestación filtra la pregunta, recupera 3 fragmentos y genera con citas; LangGraph pide aprobación humana antes de activar nuevas instrucciones.
- Exposición: el Servicio FastAPI recibe la pregunta en POST /consultas y devuelve la respuesta con sus fuentes y el trace_id.
- Empaquetado: el Contenedor Docker reúne el servicio y monta como volumen los datos que deben conservarse; la clave entra al arrancar y no queda en la imagen.
- Interfaz: la Página web Next.js envía la pregunta al Servicio FastAPI y muestra la respuesta con sus fuentes.
- Historial: SQLite guarda el alias, el código y las consultas con correo y RUT ocultos.

## 4. Criterios de aceptación
[PENDIENTE: se completa en el Bloque 34]

## 5. Plan de construcción por hitos
[PENDIENTE: se completa en el Bloque 34]
