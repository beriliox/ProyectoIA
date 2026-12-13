# Decisiones de arquitectura

Qué se decidió, por qué, qué se descartó y qué cuesta. El README las resume.

## D-01 Recuperación por significado con un umbral de distancia

- **Estado:** vigente
- **Contexto:** Las personas preguntan con palabras distintas a las de las fuentes, y si no hay texto pertinente el
  asistente no debe responder.
- **Decisión:** El corpus se indexa con embeddings (una sección por fragmento) y solo llegan al modelo los fragmentos
  con distancia bajo UMBRAL_DISTANCIA (0.65).
- **Alternativas descartadas:** Buscar por palabras clave: no reconoce sinónimos. Entregar todo el corpus al modelo:
  más caro por consulta y sin una cita precisa.
- **Costo:** Una llamada de embeddings por consulta, y el umbral se calibró con pocas preguntas: con margen corto
  puede bloquear una pregunta válida o dejar pasar una ajena.

## D-02 Los cálculos los hace Python, no el modelo

- **Estado:** vigente
- **Contexto:** El modelo respondía de memoria el tramo de Fonasa y se equivocaba.
- **Decisión:** La ruta de cálculo obliga al agente a usar una herramienta en Python antes de responder.
- **Alternativas descartadas:** Pedirle al modelo que calcule con las reglas en el prompt: el resultado variaba entre
  ejecuciones y no se podía probar sin red.
- **Costo:** Los topes de Fonasa están copiados del corpus y hay que actualizarlos; una prueba avisa si difieren.

## D-03 Reglas antes y después del modelo

- **Estado:** vigente
- **Contexto:** Una instrucción en el prompt no obliga al modelo, y un solo filtro se evade.
- **Decisión:** Se bloquean órdenes en la pregunta y en los fragmentos, y se descarta la respuesta con cifras o
  documentos que las fuentes no traen.
- **Alternativas descartadas:** Solo instrucciones en el prompt. Un segundo modelo como juez: duplica costo y cuota, y
  sus errores tampoco se pueden repetir.
- **Costo:** Las reglas no entienden paráfrasis ni afirmaciones sutiles: LIM-01, LIM-02 y LIM-03.

## D-04 Historial con alias y código, sin datos personales

- **Estado:** vigente
- **Contexto:** Se quiere recordar la conversación sin pedir RUT, correo ni contraseña.
- **Decisión:** Con consentimiento se entrega un código que se muestra una vez; se guarda solo su huella, y el RUT y
  el correo se ocultan antes de guardar.
- **Alternativas descartadas:** Cuentas con correo y contraseña: obligan a custodiar datos que el orientador no
  necesita. Guardar en el navegador: se pierde al cerrarlo y no sirve como memoria en la API.
- **Costo:** Quien pierde el código pierde su historial, y no hay forma de recuperarlo.

## D-05 Plan gratuito de Gemini con error claro

- **Estado:** vigente
- **Contexto:** El proyecto es del curso y no tiene presupuesto; el proveedor a veces se satura.
- **Decisión:** Cada llamada tiene timeout y reintentos; si falla, la API responde 503 o 504 y no inventa una
  respuesta.
- **Alternativas descartadas:** Plan pagado: cuesta dinero. Modelo local: no cabe en el equipo ni en la imagen.
  Responder sin modelo: entregaría texto que parece respuesta y no lo es.
- **Costo:** Un tope de 500 solicitudes diarias; al agotarse no hay respuestas hasta el día siguiente (LIM-04).

## D-06 API, interfaz y base en contenedores separados

- **Estado:** vigente
- **Contexto:** La interfaz es una pieza de demostración y no debe alcanzar la base ni la clave.
- **Decisión:** compose.yml levanta tres servicios en dos redes; la interfaz solo habla con la API.
- **Alternativas descartadas:** Una sola imagen: la interfaz heredaría la clave. Página servida por la API: mezcla la
  interfaz temporal con el servicio que se va a conservar.
- **Costo:** Más piezas que arrancar en orden y varios puertos libres.

## D-07 La referencia de la API se genera y se comprueba

- **Estado:** vigente
- **Contexto:** Un documento escrito a mano se desactualiza sin que nadie lo note.
- **Decisión:** docs/api.md se genera ejecutando ejemplos contra el servicio, y una prueba falla si quedó viejo.
- **Alternativas descartadas:** Escribirlo a mano. Usar solo /docs de FastAPI: no muestra ejemplos de cada error.
- **Costo:** Cada operación nueva exige un ejemplo, y las respuestas del documento vienen de un modelo de mentira.
