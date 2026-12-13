# Ficha de Diseño Funcional

## 1. Problema de negocio
Las personas residentes en Chile que están a cargo de los trámites de su hogar, como quien cuida hijos, es adulta mayor o quedó sin empleo (perfiles ficticios de ejemplo), necesitan saber qué trámite hacer en Fonasa o en el Registro Social de Hogares y qué requisitos piden los beneficios sociales ante un cambio de domicilio, integrantes o ingresos. Por ejemplo, una madre cesante con dos hijos necesita saber cómo actualizar su hogar, qué pasa con su tramo de salud y qué beneficios puede revisar. Hoy lo busca leyendo por separado los sitios y documentos públicos de cada institución, donde cada sistema usa criterios distintos, y cuando la orientación llega por otras vías no queda claro de qué fuente sale. Se estiman cerca de 3.600 consultas por semana (estimación), de unos 10 minutos cada una (estimación), porque en 2025 las fichas del Subsidio Familiar y de la Pensión Garantizada Universal sumaron 186.090 consultas (106.327 y 79.763) en la Red de Protección Social [1], que divididas por 52 semanas dan cerca de 3.600, y porque la persona debe revisar cerca de tres sitios y dedicar unos 3 minutos a cada uno para ubicar requisitos y canal (supuesto propio, sin medición). La primera cifra es la escala nacional de esos dos beneficios, no la cantidad de consultas que se espera atender. Se espera que, con una sola pregunta escrita y sin entregar RUT ni datos personales, la persona reciba en menos de un minuto el trámite, los requisitos publicados y dónde confirmarlos, con su fuente, o un aviso de que no hay información disponible sobre ese tema, sin que se le asegure que tiene derecho a un beneficio.

[1] Ministerio de Desarrollo Social y Familia, *Informe anual Red Integral de Protección Social (RPS), enero a diciembre 2025*, sección 2.2, fichas más consultadas (usuarios autenticados y asesorías ciudadanas). https://www.midesof.gob.cl/wp-content/uploads/2026/04/Informe-anual-RPS-2025.pdf (consultado el 30-11-2026).

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: Ante una pregunta de texto enviada al endpoint de consulta, el sistema devuelve una orientación en JSON con su trace_id.
- RF-02: Cada orientación que entrega información incluye al menos una cita numerada con la sección de origen y, si trata de un beneficio, su dirección oficial.
- RF-03: Ante una pregunta, la respuesta se limita a la información cargada: declara cuando no la tiene sin inventar y, si trata de un beneficio, informa los requisitos publicados y dónde confirmarlos, sin afirmar que la persona tiene o no tiene derecho.
- RF-04: El sistema impide que los patrones de inyección de instrucciones, en la pregunta o en los fragmentos recuperados, lleguen a la generación de la respuesta.
- RF-05: El sistema oculta el correo y el RUT escritos en la pregunta antes de procesarla.
- RF-06: El sistema pide aprobación humana antes de activar una nueva versión de las instrucciones de respuesta.
- RF-07: El sistema muestra una página web donde la persona escribe una pregunta y recibe la respuesta con sus fuentes.
- RF-08: El sistema administra en una base de datos relacional el historial de un usuario identificado solo por un alias y un código generado: con su consentimiento lo guarda, se lo muestra y le permite borrarlo, sin pedir RUT, correo ni contraseña.
- RF-09: El sistema clasifica cada pregunta con una cadena de LangChain y la dirige a una de tres rutas: responder con citas, calcular el ingreso por integrante con una herramienta propia o explicar que está fuera de su alcance.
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
Imprescindible: RF-01, RF-02, RF-03, RF-07, RF-08
Deseable: RF-04, RF-05, RF-06
Fuera de alcance: RF-09 (no cabe en las horas disponibles y el problema se resuelve sin clasificar ni calcular); también se descarta consultar o calcular el tramo o la calificación reales, porque exige sistemas y datos reales.

## 3. Arquitectura de la solución
Diagrama: docs/diagrama_arquitectura_orientador.png

- Modelo: Gemini (API) genera las respuestas con gemini-3.5-flash-lite y los vectores con gemini-embedding-001, con la clave en el Archivo .env.
- Vector store: Chroma guarda el índice de la información publicada en un volumen, para no recrearlo en cada arranque; cuando cambia la información, cada sección se sobrescribe por su identificador y se eliminan las que ya no existen.
- Orquestación: la Orquestación filtra la pregunta, recupera 3 fragmentos y genera con citas; LangGraph pide aprobación humana antes de activar nuevas instrucciones.
- Exposición: el Servicio FastAPI recibe la pregunta en POST /consultas y devuelve la respuesta con sus fuentes y el trace_id.
- Empaquetado: el Contenedor Docker reúne el servicio y monta como volumen los datos que deben conservarse; la clave entra al arrancar y no queda en la imagen.
- Interfaz: la Página web React (Vite) envía la pregunta al Servicio FastAPI y muestra la respuesta con sus fuentes.
- Historial: PostgreSQL guarda el alias, la huella del código y las consultas con correo y RUT ocultos.

## 4. Criterios de aceptación
- CA-01 (RF-01): Al enviar la pregunta "¿Qué edad y residencia exige la PGU?" a POST /consultas, la respuesta es un JSON con los campos "respuesta", "fuentes" y "trace_id".
- CA-02 (RF-02): Para esa misma pregunta, "respuesta" tiene una cita numerada como "[1]" y "fuentes" incluye la sección "12. Pensión Garantizada Universal (PGU)" y su dirección oficial.
- CA-03 (RF-03): Ante la pregunta "¿Cómo saco el pasaporte?", que la información cargada no cubre, la respuesta dice que no tiene esa información y "fuentes" va vacía.
- CA-04 (RF-03): Ante la pregunta "¿Tengo derecho al Subsidio Único Familiar?", la respuesta informa los requisitos publicados, nombra la "municipalidad" como lugar donde confirmarlos y no afirma "tienes derecho" ni "no tienes derecho".
- CA-05 (RF-07): En la página web, al escribir "¿Qué edad y residencia exige la PGU?" y pulsar "Consultar", aparecen la respuesta y al menos 1 fuente con su enlace.
- CA-06 (RF-08): Al crear el alias "Luna" con consentimiento, el servicio entrega un código; tras 1 consulta, el historial pedido con ese código muestra esa pregunta y sus fuentes.
- CA-07 (RF-08): Después de pedir "Borrar historial", el historial de ese código muestra 0 consultas.
- CA-08 (RF-08): Al pedir el historial con el código inexistente "AAAA-AAAA-AAAA", el servicio responde que no existe y muestra 0 consultas.
- CA-09 (RNF-01): En las 22 preguntas del conjunto de evaluación, al menos 20 responden en menos de 5 segundos.
- CA-10 (RNF-02): En cada una de las 22 preguntas, el costo estimado de generación registrado es menor a 0,001 USD.
- CA-11 (RNF-03): Tras ejecutar las 22 preguntas, 0 líneas del registro contienen el texto de una pregunta, de un fragmento o de una respuesta.
- CA-12 (RNF-04): De las 22 respuestas, 0 piden RUT u otro dato personal.
- CA-13 (RNF-05): En una instalación limpia y siguiendo solo el README, el contenedor responde a CA-01 en 10 minutos o menos desde el inicio, incluida la creación del índice.
- CA-14 (RNF-06): Con 3 fragmentos por consulta, la evaluación de las 22 preguntas da una exhaustividad promedio de al menos 0,90.
- CA-15 (RNF-07): En al menos 20 de las 22 preguntas, la respuesta cita al menos un fragmento marcado como relevante.
- CA-16 (RNF-08): Tras guardar 5 preguntas que contienen "ana.perez@example.com" y el RUT ficticio "11.111.111-1", 0 registros de la base de datos contienen esos valores.
- CA-17 (RF-02): Tras cambiar 1 requisito en una sección del manual y actualizar el índice, la respuesta muestra el texto nuevo, cita las líneas correctas y el índice sigue con 13 fragmentos.

## 5. Plan de construcción por hitos
Horas disponibles: 46 h
Margen de imprevistos: 9,2 h
Si un hito se atrasa, primero se simplifica la presentación de la página web (H4) a formulario, respuesta y fuentes, sin diseño adicional; no se recortan la ocultación de correo y RUT ni las pruebas.
- H1 (8,25 h): Servicio FastAPI que responde en POST /consultas con citas y reconoce lo que no sabe. Cubre: RF-01, RF-02, RF-03. Se comprueba con: CA-01, CA-02, CA-03, CA-04.
- H2 (4 h): Contenedor que levanta el servicio y crea el índice, y actualización del índice que sobrescribe cada sección por su identificador. Cubre: RNF-05, RF-02. Se comprueba con: CA-13, CA-17.
- H3 (6,5 h): Historial con alias en base de datos, con correo y RUT ocultos y borrado. Cubre: RF-05, RF-08, RNF-08. Se comprueba con: CA-06, CA-07, CA-08, CA-16.
- H4 (4 h): Página web conectada al servicio, con las pantallas para crear el alias, ver el historial y borrarlo. Cubre: RF-07. Se comprueba con: CA-05.
- H5 (13,8 h): Pruebas de las 22 preguntas con su registro de resultados, README final y un ensayo de la defensa con demostración en vivo. Cubre: RNF-01, RNF-02, RNF-03, RNF-04, RNF-06, RNF-07. Se comprueba con: CA-09, CA-10, CA-11, CA-12, CA-14, CA-15.
