# Bloque 33: ficha de diseño funcional del proyecto propio

Clase del 26 de noviembre de 2026. Esta guía explica el Bloque 33 del curso (Módulo 3, primer bloque después del Gate 2), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | De la idea al alcance: problema, requerimientos, MVP | [23476](https://learning-pro.skillnest.com/mod/page/view.php?id=23476) |
| 2 | Cómo acotar un proyecto ambicioso al tiempo disponible | [23477](https://learning-pro.skillnest.com/mod/page/view.php?id=23477) |
| 3 | Completa tu ficha de diseño funcional [Actividad práctica] | [23478](https://learning-pro.skillnest.com/mod/page/view.php?id=23478) |

**Este bloque sí tiene entrega:** `docs/ficha_diseno_funcional.md` (secciones 1 a 3), `docs/diagrama_arquitectura.png`, `crear_ficha.py` y `verificar_ficha.py`, con su commit. El siguiente es el Bloque 34, que completa las secciones 4 y 5 de la ficha.

---

## 1. El panorama general

Hasta el Módulo 2 se construyeron **piezas**: llamadas a la API, un flujo con LangChain, un RAG con índice persistido, un agente con aprobación humana y logs con `trace_id`. En el Módulo 3 esas piezas se convierten en **una solución completa y propia**, que se expone como servicio, se empaqueta en un contenedor, se prueba, se documenta y se defiende ante un jurado (Gate 3).

Todo eso depende de una decisión que se toma **antes de escribir código**: qué se va a construir exactamente, y qué no.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Las tres primeras decisiones de diseño | Problema sin nombrar la solución, RF y RNF verificables, el MVP en tres cajones |
| 2 | Recortar con números | `presupuesto_alcance.py`: factor de novedad, reservas, orden de entrada y capas obligatorias |
| 3 | Actividad: la ficha propia | `crear_ficha.py`, las secciones 1 a 3, el diagrama y `verificar_ficha.py` |

**No hay dependencias nuevas:** todo usa la biblioteca estándar.

### Por qué se diseña antes de programar

Un proyecto sin diseño falla de una de dos maneras:
- **Queda a medias**, porque el alcance era mayor que el tiempo.
- **Se termina pero no resuelve nada concreto**, porque nadie definió qué significaba "resolverlo".

Las dos se descubren tarde, cuando rehacer ya es caro. Diseñar primero es **la forma más barata de equivocarse**: corregir una frase cuesta minutos, y corregir una decisión de arquitectura en la semana final cuesta días.

| Qué decides al diseñar | Qué pasa si lo dejas para después |
|---|---|
| El problema | Una demostración vistosa que no resuelve nada. En la defensa no puedes explicar para quién es ni qué mejora |
| Los requerimientos | A mitad de camino descubres que "funcionar" significaba cosas distintas (rápido, seguro, fácil de instalar) y nadie había escrito cuánto |
| El alcance | Funcionalidades a medias y ninguna de punta a punta. Una terminada vale más que tres a medias |
| La arquitectura | Piezas elegidas por costumbre que chocan en la integración cuando queda poco tiempo |

### La Ficha de Diseño Funcional: cinco secciones

Es un documento corto que vive en `docs/ficha_diseno_funcional.md`, versionado con Git. **Forma parte de la evidencia del Gate 3**, así que se escribe pensando en que otra persona la leerá.

| Sección | Qué responde | Dónde se completa |
|---|---|---|
| 1. Problema de negocio | Quién tiene el problema, qué pasa hoy, cuánto cuesta y qué resultado se espera | Bloque 33 |
| 2. Requerimientos y alcance (MVP) | Qué hace el sistema, qué tan bien lo hace y qué entra primero | Bloque 33 |
| 3. Arquitectura de la solución | Qué piezas lo componen y cómo se conectan | Bloque 33 (práctica) |
| 4. Criterios de aceptación | Cómo se comprueba cada requerimiento imprescindible | Bloque 34 |
| 5. Plan de construcción por hitos | En qué orden se construye y qué se entrega en cada etapa | Bloque 34 |

### El caso de ejemplo de todo el módulo

Un **asistente de soporte de una tienda en línea ficticia** que responde sobre devoluciones y envíos a partir de un manual en PDF, el mismo del Gate 2. Sirve de modelo para ver la forma de cada decisión; el proyecto propio puede ser otro.

---

## 2. Lección 1: de la idea al alcance

Esta lección no ejecuta código: se trabaja con texto y decisiones. Hace falta tener a mano:
- **Los componentes del Módulo 2:** el RAG con índice persistido (U2.5), la orquestación con LangChain y LangGraph (U2.3 y U2.4), el logging con `trace_id` (U2.7) y el Gate 2. El alcance tiene que apoyarse en estos componentes, no en piezas que todavía no existen.
- **El perfil de egreso** elegido en la Ficha de Alineación Técnica (Unidad 1.1).

### La plantilla de la ficha

```markdown
# Ficha de Diseño Funcional

## 1. Problema de negocio
[COMPLETAR: quién tiene el problema, qué pasa hoy, cuánto cuesta
(estimación) y qué resultado se espera. Sin nombrar la solución.]

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: [COMPLETAR: algo que el sistema hace y se puede observar]
### Requerimientos no funcionales
- RNF-01: [COMPLETAR: qué tan bien lo hace, con un número]
### Alcance
Imprescindible: [COMPLETAR: ids de los RF que forman el MVP]
Deseable: [COMPLETAR: ids de los RF que solo entran si sobra tiempo]
Fuera de alcance: [COMPLETAR: ids de los RF descartados, con motivo]

## 3. Arquitectura de la solución
[COMPLETAR: referencia al diagrama (por ejemplo,
docs/diagrama_arquitectura.png) y una frase por cada decisión: modelo,
vector store, orquestación, exposición y empaquetado.]

## 4. Criterios de aceptación
[PENDIENTE: se completa en el Bloque 34]

## 5. Plan de construcción por hitos
[PENDIENTE: se completa en el Bloque 34]
```

Tres convenciones:
- **Los títulos de las secciones no se renombran:** el verificador los busca por número y nombre.
- **Las marcas `[COMPLETAR]` se borran** al escribir el contenido. Mientras quede una en las secciones 1 a 3, el verificador avisa que la sección no está terminada.
- **Las secciones 4 y 5 quedan con `[PENDIENTE]`** hasta el Bloque 34.

### Paso 1: el problema de negocio, sin nombrar la solución

Un buen problema responde **cuatro preguntas** y **no menciona la solución**. Si escribes "necesito un chatbot con RAG", ya elegiste la respuesta y nadie puede comprobar si era la adecuada. Si escribes "el equipo tarda ocho minutos por consulta", cualquiera puede verificar si tu sistema lo mejora.

| Pregunta | Ejemplo (tienda ficticia) | Error común |
|---|---|---|
| ¿Quién lo tiene? | El equipo de soporte de una tienda en línea ficticia | "Los usuarios" (¿cuáles? ¿cuántos?) |
| ¿Qué pasa hoy? | Busca a mano en un PDF de 40 páginas para responder devoluciones y envíos | "Es lento", sin decir qué es lento |
| ¿Cuánto cuesta? | Unas 60 consultas semanales (estimación), cerca de 8 minutos cada una | Una cifra inventada sin declarar que es estimación, o ninguna cifra |
| ¿Qué resultado se espera? | Cualquier integrante del equipo obtiene una respuesta con su fuente en menos de un minuto | "Mejorar la atención" |

Unidas, forman el párrafo de la sección 1:

```text
El equipo de soporte de una tienda en línea ficticia responde unas 60 consultas semanales
(estimación) sobre devoluciones y envíos buscando a mano en un PDF de 40 páginas. Cada consulta
toma cerca de 8 minutos y las respuestas varían según quién conteste. Se espera que cualquier
integrante del equipo obtenga una respuesta con su fuente en menos de un minuto.
```

No aparece "chatbot", ni "RAG", ni el nombre de ningún modelo: eso es la solución y va en la sección 3.

Dos reglas para la cifra de costo:
- **Se declara como estimación**, con esa palabra.
- **Sale de un razonamiento que puedes explicar en voz alta.** Una cifra inventada que aparenta ser un dato real se descubre en la defensa.

**Restricción del programa:** el problema debe poder resolverse con **datos simulados o públicos**. Uno que exija sistemas o datos reales de una empresa se descarta, porque no se puede probar ni mostrar en la defensa.

#### Cómo cambia el problema según el perfil de egreso

No es una regla rígida, pero ayuda a no elegir un problema que dependa justo de lo que menos dominas:

| Perfil de egreso | Qué proyecto conviene | Ejemplo de problema (ficticio) |
|---|---|---|
| Backend / Integración de APIs | Lógica de negocio con varias reglas y más de una fuente | Logística decide si un pedido puede reenviarse cruzando la política de envíos (documento) con el estado del pedido (datos simulados) |
| Frontend / Producto | Backend acotado y respuesta clara, estructurada y fácil de usar | Personas nuevas consultan beneficios internos y necesitan respuestas cortas, con la fuente visible y formato estable |
| QA / Soporte técnico | Robustez tan importante como la función, con una Matriz de Pruebas exigente | Un asistente de diagnóstico guía a quien atiende una impresora ficticia que falla, a partir de sus manuales |
| Data / DevOps junior | Base documental más grande o variada, con contenedor y observabilidad cuidados | Un asistente consulta los manuales de cuatro equipos ficticios y el índice se reconstruye desde cero con un comando |

### Paso 2: requerimientos funcionales y no funcionales

- **RF (funcionales):** qué hace el sistema. Se observan desde fuera con una petición y una respuesta.
- **RNF (no funcionales):** qué tan bien lo hace. **Siempre llevan un número medible.**

La prueba que separa un requerimiento bueno de uno vago es una sola pregunta: **¿qué prueba harías para decir que se cumple?** Si no puedes responderla, el requerimiento no está terminado.

| Escrito así (vago) | Escrito así (verificable) |
|---|---|
| El sistema responde preguntas. | RF-01: El usuario envía una pregunta de texto a un endpoint de consulta y recibe una respuesta en JSON. |
| Usa los documentos. | RF-02: Cada respuesta incluye al menos una fuente citada con el nombre del documento. |
| Que sea rápido. | RNF-01: El endpoint responde en menos de 5 segundos en al menos 9 de cada 10 consultas de prueba. |
| Que sea seguro. | RNF-02: En los registros de las 10 consultas de prueba, ninguna línea contiene el texto completo de la pregunta ni de los documentos, solo longitudes y conteos. |
| Que sea fácil de instalar. | RNF-03: El servicio levanta desde cero en un contenedor, siguiendo el README, en menos de 10 minutos. |

Las cuatro categorías de RNF, para no olvidar una dimensión entera:

| Categoría | Pregunta que la define | Ejemplo con número |
|---|---|---|
| Rendimiento | ¿Cuánto tarda o cuánto cuesta? | Menos de 5 segundos en 9 de 10 consultas de prueba |
| Seguridad y privacidad | ¿Qué datos no deben quedar expuestos? | Ninguna de las 10 consultas de prueba deja la pregunta completa en los logs |
| Operación | ¿Qué tan fácil es instalarlo y ejecutarlo? | Levanta desde cero en menos de 10 minutos siguiendo el README |
| Calidad de la respuesta | ¿Qué tan fiable es lo que responde? | Al menos 8 de 10 respuestas del conjunto de prueba citan la fuente correcta |

Cuatro reglas para escribirlos:
1. **Un RF, un verbo observable.** "El usuario consulta y aprueba" son dos requerimientos: se construyen y se prueban por separado.
2. **Numeración estable** (RF-01, RF-02, RNF-01...). Si descartas uno, **no renumeres**: los criterios de aceptación y el plan por hitos del Bloque 34 usan esos identificadores.
3. **Mínimo orientativo:** al menos 3 RF y 2 RNF, cada RNF con un número.
4. **Apóyate en lo que ya mediste.** Latencia y costo vienen de la U2.5; los registros sin contenido sensible, de la U2.7. Un RNF que se apoya en algo ya medido es más fácil de cumplir y de demostrar.

### Paso 3: el MVP en tres cajones

El **MVP** (producto mínimo viable) es lo mínimo que resuelve el problema de punta a punta. No es una versión mala del proyecto: es **la más corta que atraviesa todas las capas que el programa evalúa**: la exposición como servicio, el componente de IA (recuperación o agente) y el contenedor.

Cada RF va a **exactamente un** cajón:

| Cajón | Qué significa |
|---|---|
| ✅ Imprescindible | Sin esto el problema de la sección 1 no queda resuelto. Orientativamente, **no más de cinco** |
| ⭐ Deseable | Mejora la solución, pero solo entra si sobra tiempo una vez terminados los imprescindibles |
| 🚫 Fuera de alcance | Se descarta de forma explícita, **con el motivo escrito**: exige datos o sistemas reales, no cabe en el tiempo, o el programa no incluye esa tecnología |

Dos preguntas, **en este orden**:
1. ¿Se puede construir y probar con datos simulados o públicos y con lo que incluye el programa? Si no, va a fuera de alcance, por útil que sea.
2. ¿Sin él el problema de la sección 1 queda sin resolver? Si sí, imprescindible; si no, deseable.

La matriz del ejemplo:

| Requerimiento | ¿Sin él el problema queda sin resolver? | ¿Se puede con datos simulados y lo del programa? | Cajón | Motivo |
|---|---|---|---|---|
| RF-01: Endpoint de consulta con respuesta en JSON | Sí | Sí | Imprescindible | Es la entrada del sistema: sin él no hay servicio |
| RF-02: Respuesta con fuente citada | Sí | Sí | Imprescindible | Distingue una respuesta fiable de una inventada |
| RF-03: Estado de un envío con datos simulados | Sí | Sí, con datos simulados | Imprescindible | Cubre el segundo tipo de consulta, sin sistemas reales |
| RF-04: Aprobación humana antes de un reembolso | No | Sí | Deseable | Aporta control, pero el problema se resuelve sin ella |
| RF-05: Interfaz web con historial | No | No | Fuera de alcance | El programa no incluye una unidad de interfaz web |
| RF-06: Sistema de pedidos real de la empresa | No | No | Fuera de alcance | Exige sistemas y datos reales |

En la sección 2 de la ficha se escribe así:

```text
Imprescindible: RF-01, RF-02, RF-03
Deseable: RF-04
Fuera de alcance: RF-05 (no hay frontend en el programa), RF-06 (requiere sistemas y datos reales)
```

Para comprobar el reparto: **si mañana solo pudieras entregar los imprescindibles, ¿el problema quedaría resuelto?**
- Si no, falta algún imprescindible.
- Si sí, pero hay siete, probablemente sobran.

"Fuera de alcance" **no es un fracaso**: es una decisión documentada. En la defensa, explicar con claridad qué dejaste fuera y por qué muestra criterio de diseño.

### Autochequeo

| Caso | Respuesta | Tu respuesta es correcta si... |
|---|---|---|
| "El sistema debe ser rápido y fácil de usar." ¿Es válido? | No: ninguna frase tiene número ni prueba | Al reescribirlo, cada RNF tiene **métrica** (qué se mide), **umbral** (cuánto) y **conjunto de prueba** (con qué) |
| "El usuario consulta el estado de su pedido en el sistema real." ¿Qué cajón? | Fuera de alcance: exige sistemas reales | Propones una versión equivalente con datos que tú preparas, que sí puede ser imprescindible |
| "Necesito un asistente con RAG y Chroma." ¿Qué falla? | Nombra la solución, no el problema | La reescritura responde las cuatro preguntas y no contiene "RAG", "chatbot", "modelo" ni "LLM" |
| Tienes ocho imprescindibles. ¿Qué haces? | Casi seguro es alcance excesivo: mueve a deseable lo que no sea necesario | Te quedan como máximo cinco y el problema sigue resuelto solo con ellos |

### Errores frecuentes al diseñar

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| El problema empieza con "Construir un..." o menciona el modelo | Describe la solución | Reescribir con las cuatro preguntas y dejar la tecnología para la sección 3 |
| Los RNF dicen "escalable", "intuitivo" o "seguro" | No tienen número ni prueba | Añadir una cifra y el conjunto de prueba: "en 9 de 10 consultas de prueba" |
| Todo está marcado como imprescindible | No se priorizó | Aplicar la pregunta de los imprescindibles y dejar como máximo cinco |
| El alcance depende de un sistema o datos reales | Se diseñó para un cliente real, no para el programa | Pasar ese RF a fuera de alcance y proponer una versión con datos simulados |
| Un RF no corresponde a ningún componente del Módulo 2 | El diseño se apoya en una pieza que no existe | Reemplazarlo por uno que reutilice el RAG, la orquestación o los logs, o moverlo a fuera de alcance |

---

## 3. Lección 2: cómo acotar un proyecto ambicioso al tiempo disponible

Casi todos los proyectos empiezan demasiado grandes. Cada funcionalidad, vista de a una, parece razonable; el problema aparece **al sumarlas contra el tiempo que de verdad queda**.

La lección recorta con un método que se puede ejecutar y discutir con números:
1. Estimar horas por funcionalidad.
2. Corregir la estimación cuando hay tecnología nueva.
3. Reservar tiempo para probar, documentar y defender.
4. Ordenar por prioridad hasta que se acaba el presupuesto.

El resultado del script **no es una verdad: es un punto de partida** para una conversación honesta sobre qué entra y qué no. Lo que decide eres tú.

**Prerrequisitos:** Python 3.10 o superior con un entorno virtual activo, y una carpeta `presupuesto/` donde los bloques de los pasos 1 a 3 se agregan, en orden, a `presupuesto_alcance.py`. No llama a ninguna API ni usa librerías externas. Antes de ejecutar, conviene confirmar que estás en esa carpeta (`pwd` / `ls`, o `cd` / `dir` en el Símbolo del sistema de Windows).

### El pedido: una lista de deseos de 71 horas

El cliente ficticio de la tienda quiere ampliar el proyecto con diez funcionalidades:

| Id | Funcionalidad | Horas | Capa | Prioridad inicial | Novedad | Sistema real |
|---|---|---|---|---|---|---|
| RF-01 | Endpoint de consulta con respuesta y fuentes | 2 | api | Imprescindible | Sí | No |
| RF-02 | Recuperación con citas desde el índice persistido | 2 | rag | Imprescindible | No | No |
| RF-03 | Contenedor que levanta el servicio con un comando | 2 | contenedor | Imprescindible | Sí | No |
| RF-04 | Conexión al sistema de pedidos real de la empresa | 10 | otra | Imprescindible | Sí | Sí |
| RF-05 | Consulta de estado de envío con datos simulados | 2 | otra | Deseable | No | No |
| RF-06 | Aprobación humana antes de generar un reembolso | 3 | otra | Deseable | No | No |
| RF-07 | Integración con WhatsApp | 8 | otra | Deseable | Sí | Sí |
| RF-08 | Interfaz web con login e historial | 12 | otra | Deseable | Sí | No |
| RF-09 | Panel de métricas con gráficos | 6 | otra | Deseable | Sí | No |
| RF-10 | Respuestas en tres idiomas | 4 | otra | Deseable | No | No |

Es un ejercicio aparte, con su propia numeración. Aquí el contenedor figura como funcionalidad porque cuesta horas; en la ficha puede ir como RNF. **Lo que importa es que el presupuesto lo cuente.**

### Las cuatro reglas del presupuesto

| # | Regla | Por qué |
|---|---|---|
| 1 | **Factor de novedad × 1,5** | Una tecnología que nunca usaste incluye aprender, equivocarse y volver a intentar. 2 horas estimadas cuentan como 3 |
| 2 | **Reserva del 30 % para pruebas, documentación y defensa** | El Gate 3 no evalúa solo que funcione: pruebas, documentación y demostración con defensa suman 25 de 100 puntos (10, 5 y 10). Ese tiempo se reserva desde el diseño |
| 3 | **Margen de imprevistos del 20 %** | Algo siempre falla: una dependencia que no instala, un error de integración, un día perdido |
| 4 | **Orden de entrada** | Primero los imprescindibles y, dentro de cada grupo, los más baratos. Se descarta de entrada todo lo que exija datos o sistemas reales, **aunque el cliente lo haya marcado como imprescindible** |

Con 20 horas disponibles (valor del ejemplo; en el proyecto propio van las horas reales):

| Concepto | Cálculo | Horas |
|---|---|---|
| Horas disponibles | Dato del ejemplo | 20,0 |
| Reserva para pruebas, documentación y defensa | 30 % de 20 | 6,0 |
| Margen de imprevistos | 20 % de 20 | 4,0 |
| **Presupuesto neto para construir** | 20 − 6 − 4 | **10,0** |

### Paso 1: los datos y las reglas, en código

Todo lo que cambiarías según tu caso queda arriba y con nombre, no escondido dentro de una fórmula:

```python
# Tareas con tecnologia que nunca usaste cuestan mas de lo que parece
FACTOR_NOVEDAD = 1.5
# Horas de laboratorio y evidencia que quedan en el modulo
HORAS_DISPONIBLES = 20
# Parte reservada para pruebas, documentacion y ensayo de la defensa
RESERVA_PRUEBAS_DOCS = 0.30
# Parte reservada para imprevistos
MARGEN_IMPREVISTOS = 0.20
CAPAS_OBLIGATORIAS = {"api", "rag", "contenedor"}

funcionalidades = [
    {"id": "RF-01", "horas": 2, "capa": "api",
     "nombre": "Endpoint de consulta con respuesta y fuentes",
     "tipo": "imprescindible", "novedad": True, "sistema_real": False},
    {"id": "RF-02", "horas": 2, "capa": "rag",
     "nombre": "Recuperacion con citas desde el indice persistido",
     "tipo": "imprescindible", "novedad": False, "sistema_real": False},
    {"id": "RF-03", "horas": 2, "capa": "contenedor",
     "nombre": "Contenedor que levanta el servicio con un comando",
     "tipo": "imprescindible", "novedad": True, "sistema_real": False},
    {"id": "RF-04", "horas": 10, "capa": "otra",
     "nombre": "Conexion al sistema de pedidos real de la empresa",
     "tipo": "imprescindible", "novedad": True, "sistema_real": True},
    {"id": "RF-05", "horas": 2, "capa": "otra",
     "nombre": "Consulta de estado de envio con datos simulados",
     "tipo": "deseable", "novedad": False, "sistema_real": False},
    {"id": "RF-06", "horas": 3, "capa": "otra",
     "nombre": "Aprobacion humana antes de generar un reembolso",
     "tipo": "deseable", "novedad": False, "sistema_real": False},
    {"id": "RF-07", "horas": 8, "capa": "otra",
     "nombre": "Integracion con WhatsApp",
     "tipo": "deseable", "novedad": True, "sistema_real": True},
    {"id": "RF-08", "horas": 12, "capa": "otra",
     "nombre": "Interfaz web con login e historial",
     "tipo": "deseable", "novedad": True, "sistema_real": False},
    {"id": "RF-09", "horas": 6, "capa": "otra",
     "nombre": "Panel de metricas con graficos",
     "tipo": "deseable", "novedad": True, "sistema_real": False},
    {"id": "RF-10", "horas": 4, "capa": "otra",
     "nombre": "Respuestas en tres idiomas",
     "tipo": "deseable", "novedad": False, "sistema_real": False},
]
```

`CAPAS_OBLIGATORIAS` son las capas que el MVP no puede dejar sin cubrir: API, componente de IA con RAG y contenedor. Si el proyecto no usa RAG, se cambia por la capa de IA que sí use, por ejemplo `"agente"`.

### Paso 2: calcular horas reales y recortar

```python
def horas_reales(f):
    return f["horas"] * (FACTOR_NOVEDAD if f["novedad"] else 1)


def presupuesto():
    neto = 1 - RESERVA_PRUEBAS_DOCS - MARGEN_IMPREVISTOS
    return round(HORAS_DISPONIBLES * neto, 2)


def recortar(lista):
    limite = presupuesto()
    usado = 0.0
    dentro, fuera = [], []
    orden = sorted(
        lista,
        key=lambda f: (f["tipo"] != "imprescindible", horas_reales(f)),
    )
    for f in orden:
        h = horas_reales(f)
        if f["sistema_real"]:
            fuera.append((f, "requiere datos o sistemas reales"))
        elif usado + h <= limite:
            dentro.append(f)
            usado += h
        else:
            fuera.append((f, "no cabe en el presupuesto"))
    return dentro, fuera, usado
```

- **`round` en `presupuesto`** evita que un error de decimales de punto flotante deje afuera una tarea que cabe justo.
- **La clave de orden es una tupla.** El primer valor es `False` para los imprescindibles y `True` para el resto, y como `False` se ordena antes que `True`, los imprescindibles van primero. El segundo valor ordena por costo creciente dentro de cada grupo.
- **Cada funcionalidad pasa por tres preguntas, en orden:** ¿exige sistemas reales? Afuera. ¿Cabe en lo que queda? Adentro. Si no, afuera con "no cabe en el presupuesto".

### Paso 3: el informe y la primera ejecución

```python
def informe(lista):
    pedido = sum(horas_reales(f) for f in lista)
    dentro, fuera, usado = recortar(lista)
    print(
        f"Pedido: {pedido:.1f} h | Presupuesto: {presupuesto():.1f} h "
        f"({pedido / presupuesto():.1f} veces lo disponible)"
    )
    print(f"\nDENTRO DEL MVP ({usado:.1f} h):")
    for f in dentro:
        print(
            f"  {f['id']} {f['nombre']} [{f['capa']}, {horas_reales(f):.1f} h]"
        )
    print("\nFUERA DE ALCANCE:")
    for f, motivo in fuera:
        print(f"  {f['id']} {f['nombre']} -> {motivo}")
    faltantes = CAPAS_OBLIGATORIAS - {f["capa"] for f in dentro}
    if faltantes:
        print(
            "\nATENCION: capas obligatorias sin cubrir:",
            ", ".join(sorted(faltantes)),
        )
    else:
        print("\nLas tres capas obligatorias estan cubiertas.")


if __name__ == "__main__":
    informe(funcionalidades)
```

```text
Pedido: 71.0 h | Presupuesto: 10.0 h (7.1 veces lo disponible)

DENTRO DEL MVP (10.0 h):
  RF-02 Recuperacion con citas desde el indice persistido [rag, 2.0 h]
  RF-01 Endpoint de consulta con respuesta y fuentes [api, 3.0 h]
  RF-03 Contenedor que levanta el servicio con un comando [contenedor, 3.0 h]
  RF-05 Consulta de estado de envio con datos simulados [otra, 2.0 h]

FUERA DE ALCANCE:
  RF-04 Conexion al sistema de pedidos real de la empresa -> requiere datos o sistemas reales
  RF-06 Aprobacion humana antes de generar un reembolso -> no cabe en el presupuesto
  RF-10 Respuestas en tres idiomas -> no cabe en el presupuesto
  RF-09 Panel de metricas con graficos -> no cabe en el presupuesto
  RF-07 Integracion con WhatsApp -> requiere datos o sistemas reales
  RF-08 Interfaz web con login e historial -> no cabe en el presupuesto

Las tres capas obligatorias estan cubiertas.
```

El resultado se lee en tres pasos:
1. **La proporción:** se pidieron 71,0 horas y hay 10,0, es decir, 7,1 veces lo disponible. Un proyecto en esa proporción no se termina, por mucho esfuerzo que se ponga.
2. **El contenido del MVP:** exactamente las tres capas obligatorias más una consulta con datos simulados, que suman 10,0 horas.
3. **Lo que quedó afuera, con su motivo**, que es justo lo que pide la línea "Fuera de alcance" de la ficha.

Dos decisiones merecen atención:
- **RF-04:** el cliente la marcó como imprescindible, pero exige el sistema de pedidos real. Lo correcto no es forzarla adentro, sino **reemplazarla por su versión con datos simulados**, que es justo RF-05.
- **RF-06 (aprobación humana):** quedó afuera solo porque cuesta 3 horas y RF-05 cuesta 2. **El orden por costo es una heurística, no una ley.** Si para tu problema el control humano importa más, cambiar esas dos es una decisión legítima, siempre que se anote con su motivo.

### Probar otros supuestos

El valor del script está en **cambiar un supuesto y ver qué pasa**. Las variantes van en archivos aparte de la misma carpeta y, gracias a la guarda `if __name__ == "__main__"`, importar el módulo no vuelve a ejecutar el informe original.

**Sin contenedor** (`variante_sin_contenedor.py`):

```python
from presupuesto_alcance import funcionalidades, informe

sin_contenedor = [f for f in funcionalidades if f["id"] != "RF-03"]
informe(sin_contenedor)
```

```text
Pedido: 68.0 h | Presupuesto: 10.0 h (6.8 veces lo disponible)

DENTRO DEL MVP (10.0 h):
  RF-02 Recuperacion con citas desde el indice persistido [rag, 2.0 h]
  RF-01 Endpoint de consulta con respuesta y fuentes [api, 3.0 h]
  RF-05 Consulta de estado de envio con datos simulados [otra, 2.0 h]
  RF-06 Aprobacion humana antes de generar un reembolso [otra, 3.0 h]

FUERA DE ALCANCE:
  RF-04 Conexion al sistema de pedidos real de la empresa -> requiere datos o sistemas reales
  RF-10 Respuestas en tres idiomas -> no cabe en el presupuesto
  RF-09 Panel de metricas con graficos -> no cabe en el presupuesto
  RF-07 Integracion con WhatsApp -> requiere datos o sistemas reales
  RF-08 Interfaz web con login e historial -> no cabe en el presupuesto

ATENCION: capas obligatorias sin cubrir: contenedor
```

Entra la aprobación humana, pero la última línea avisa que falta el contenedor. **El script no impide ese MVP: te lo hace ver.** Un MVP que no se puede empaquetar y ejecutar en otro equipo no cumple lo que el programa evalúa, así que el aviso es una señal para volver a la lista.

**Con 15 horas en vez de 20** (`variante_horas.py`):

```python
import presupuesto_alcance as pa

pa.HORAS_DISPONIBLES = 15
pa.informe(pa.funcionalidades)
```

```text
Pedido: 71.0 h | Presupuesto: 7.5 h (9.5 veces lo disponible)

DENTRO DEL MVP (7.0 h):
  RF-02 Recuperacion con citas desde el indice persistido [rag, 2.0 h]
  RF-01 Endpoint de consulta con respuesta y fuentes [api, 3.0 h]
  RF-05 Consulta de estado de envio con datos simulados [otra, 2.0 h]

FUERA DE ALCANCE:
  RF-03 Contenedor que levanta el servicio con un comando -> no cabe en el presupuesto
  RF-04 Conexion al sistema de pedidos real de la empresa -> requiere datos o sistemas reales
  RF-06 Aprobacion humana antes de generar un reembolso -> no cabe en el presupuesto
  RF-10 Respuestas en tres idiomas -> no cabe en el presupuesto
  RF-09 Panel de metricas con graficos -> no cabe en el presupuesto
  RF-07 Integracion con WhatsApp -> requiere datos o sistemas reales
  RF-08 Interfaz web con login e historial -> no cabe en el presupuesto

ATENCION: capas obligatorias sin cubrir: contenedor
```

El presupuesto neto baja a 7,5 y los tres imprescindibles reales suman 8,0: el contenedor ya no cabe. Aquí se ve **una limitación del script**: dejó entrar RF-05, que es deseable, porque cabía en el espacio sobrante, mientras un imprescindible quedaba fuera. El aviso final lo delata.

La conclusión no es "sacar el contenedor", sino **renegociar**:
- Conseguir más horas.
- Reducir una estimación con una razón concreta.
- Simplificar la funcionalidad más cara.

Ninguna de las tres la decide un script.

### Cómo decidir cuando algo queda en el borde

Tres preguntas, en este orden:
1. **¿Sin esto, el problema de la sección 1 sigue resuelto?** Si sí, es deseable, no imprescindible.
2. **¿Hay una versión más simple que cumpla la misma función?** Por ejemplo, datos simulados en lugar del sistema real, o un idioma en lugar de tres.
3. **¿Qué costaría dejarla fuera ante el jurado?** Si puedes explicar en una frase por qué no está, es buena candidata a quedar fuera. Si necesitas disculparte, probablemente debía entrar.

### Autochequeo

| Pregunta | Respuesta |
|---|---|
| Alguien propone un panel de métricas de 6 horas con tecnología nueva. ¿Cuántas horas cuenta y qué haces? | Cuenta 9 (6 × 1,5). Con 10 horas ya ocupadas por los imprescindibles no cabe: va a deseable o fuera de alcance, y solo entra si algo sale |
| El cliente insiste en que WhatsApp es imprescindible. ¿Entra? | No: exige un sistema real. Se puede simular el canal de entrada con el mismo endpoint de consulta |
| ¿Por qué reservar el 30 % desde el inicio y no dejarlo para el final? | Porque el Gate 3 lo evalúa (25 de 100 puntos) y lo que no se reserva desde el principio se recorta primero cuando aprieta el tiempo |

### Posibles errores

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `NameError: name 'informe' is not defined` | Se llamó antes de definirla, o falta el bloque del paso 3 | Revisar el orden: constantes, lista, cuatro funciones y la llamada al final |
| `KeyError: 'capa'` | A una funcionalidad le falta una clave | Cada una lleva `id`, `nombre`, `horas`, `capa`, `tipo`, `novedad` y `sistema_real` |
| `TypeError: unsupported operand type(s) for +: 'float' and 'str'` | Un valor de `horas` entre comillas | Escribir las horas como número: `"horas": 2` |
| `TypeError: can't multiply sequence by non-int of type 'float'` | La misma causa, en una funcionalidad con novedad | Quitar las comillas de `horas` |
| `ZeroDivisionError: float division by zero` | Reserva y margen suman 100 % y el presupuesto neto queda en cero | Bajar los porcentajes para que sumen menos de 1 |
| El script termina sin imprimir nada | Otro archivo, o falta la guarda final con la llamada | Confirmar el nombre del archivo y el bloque final |
| `python: can't open file '...presupuesto_alcance.py'` | Estás en otra carpeta, o el archivo tiene otro nombre | `cd presupuesto` y confirmar con `ls` o `dir` |
| `ModuleNotFoundError: No module named 'presupuesto_alcance'` | La variante no está en la misma carpeta, o se ejecuta desde otra | Guardarla y ejecutarla dentro de `presupuesto/` |
| El prompt no muestra `(.venv)` o `python` no se reconoce | El entorno virtual no está activo o no existe | Crearlo con `python -m venv .venv` y activarlo. En PowerShell con scripts deshabilitados, usar el Símbolo del sistema con `.venv\Scripts\activate.bat` |

---

## 4. Lección 3: la actividad

Se escribe la **primera mitad de la Ficha de Diseño Funcional** del proyecto propio (secciones 1 a 3, con el diagrama) y un script verifica que esté bien armada. Las secciones 4 y 5 quedan pendientes para el Bloque 34.

### Prerrequisitos

- **El repositorio del programa con Git:** la ficha vive en `docs/` y se entrega con un commit.
- **Python 3.10 o superior** (`python --version`; si no, `python3 --version` en macOS y Linux o `py --version` en Windows) y el entorno virtual activo. Los scripts usan solo la biblioteca estándar.
- **Una idea de proyecto:** la del asistente de soporte o una propia, según el perfil de egreso, resoluble con datos simulados o públicos.
- **Una herramienta de diagramación:** por ejemplo diagrams.net (draw.io) o Excalidraw, para dibujar cajas y flechas y exportar a PNG.
- **El script de presupuesto** de la lección 2, que se reutiliza en el paso 3.

**Los dos scripts nuevos se ejecutan siempre desde la raíz del repositorio** (la carpeta que contiene `docs/`). Desde otra carpeta, la ficha se crearía o se buscaría en el lugar equivocado.

### Paso 1: crear el esqueleto con `crear_ficha.py`

```python
import os

RUTA = "docs/ficha_diseno_funcional.md"

ESQUELETO = """# Ficha de Diseño Funcional

## 1. Problema de negocio
[COMPLETAR: quién tiene el problema, qué pasa hoy, cuánto cuesta
(estimación) y qué resultado se espera. Sin nombrar la solución.]

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: [COMPLETAR: algo que el sistema hace y se puede observar]
### Requerimientos no funcionales
- RNF-01: [COMPLETAR: qué tan bien lo hace, con un número]
### Alcance
Imprescindible: [COMPLETAR: ids de los RF que forman el MVP]
Deseable: [COMPLETAR: ids de los RF que solo entran si sobra tiempo]
Fuera de alcance: [COMPLETAR: ids de los RF descartados, con motivo]

## 3. Arquitectura de la solución
[COMPLETAR: referencia al diagrama (por ejemplo,
docs/diagrama_arquitectura.png) y una frase por cada decisión: modelo,
vector store, orquestación, exposición y empaquetado.]

## 4. Criterios de aceptación
[PENDIENTE: se completa en el Bloque 34]

## 5. Plan de construcción por hitos
[PENDIENTE: se completa en el Bloque 34]
"""

if os.path.exists(RUTA):
    raise SystemExit(
        f"{RUTA} ya existe: no se sobrescribe para no perder tu trabajo."
    )
os.makedirs("docs", exist_ok=True)
with open(RUTA, "w", encoding="utf-8") as archivo:
    archivo.write(ESQUELETO)
print("Ficha creada en", RUTA)
```

```text
$ python crear_ficha.py
Ficha creada en docs/ficha_diseno_funcional.md
```

**Se niega a sobrescribir una ficha que ya existe, a propósito:** si se ejecuta por error con trabajo hecho, no se pierde nada. A partir de aquí, cada marca `[COMPLETAR: ...]` se reemplaza por contenido propio y se borra. Las secciones 4 y 5 no se tocan.

### Paso 2: la sección 1, el problema de negocio

Un párrafo de **tres a cinco frases** que responda las cuatro preguntas de la lección 1. **Sin mencionar la solución** ("chatbot", "RAG", nombres de modelos) y con la palabra "estimación" junto a la cifra de costo si lo es. El ejemplo de la tienda sirve como referencia de largo y tono, no para copiarlo.

### Paso 3: la sección 2, requerimientos y alcance

**Formato exacto:** `- RF-01: ...` y `- RNF-01: ...` (guion, espacio, identificador con dos dígitos y dos puntos). El verificador los reconoce por ese formato. Mínimo: 3 RF y 2 RNF, cada RNF con un número.

El verificador exige un número en cada RNF, pero **un número suelto no basta**:

| Incorrecto | Por qué falla | Correcto |
|---|---|---|
| "El sistema responde rápido." | Sin número: el verificador lo rechaza. "Rápido" significa cosas distintas para cada persona | "El endpoint de consulta responde en menos de 5 segundos en al menos 9 de cada 10 consultas de prueba." |
| "El sistema es seguro." | "Seguro" no se mide. También lo rechaza por no tener números | "En los registros de las 10 consultas de prueba, ninguna línea contiene el texto completo de la pregunta, solo longitudes y conteos." |
| "El servicio es fácil de instalar." | Cualitativo: no dice cuánto esfuerzo es aceptable ni cómo se verifica | "El servicio levanta desde cero en un contenedor, siguiendo el README, en menos de 10 minutos." |
| "El asistente responde bien en el 90 % de los casos." | **El verificador lo acepta** porque tiene un número, pero no dice qué es "bien" ni qué casos se usan. El script revisa la forma, no el criterio | "Al menos 8 de las 10 respuestas del conjunto de prueba citan la fuente correcta." |

**Fórmula de un RNF:** qué se mide + cuánto es aceptable + con qué conjunto de prueba se comprueba. Si falta una parte, el requerimiento no se puede comprobar, aunque el verificador lo deje pasar.

Después, cada RF va a exactamente un cajón, con las tres líneas escritas tal cual (también se leen por su nombre):

```text
Imprescindible: RF-01, RF-02, RF-03
Deseable: RF-04
Fuera de alcance: RF-05 (no hay frontend en el programa), RF-06 (requiere sistemas y datos reales)
```

**Antes de cerrar el alcance, se comprueba que cabe en el tiempo:** en `presupuesto_alcance.py` se reemplaza la lista `funcionalidades` por la propia y se ajusta `HORAS_DISPONIBLES` a las horas reales. Si el informe deja fuera algo marcado como imprescindible, o avisa "capas obligatorias sin cubrir", **se corrige la ficha antes de seguir**. Esa conversación es mucho más barata ahora que en la semana final.

### Paso 4: la sección 3, la arquitectura de la solución

La arquitectura es la respuesta técnica al problema: **cinco decisiones, una frase cada una, y un diagrama**, apoyadas en lo construido en el Módulo 2.

| Decisión | Pregunta que responde | Ejemplo del asistente de soporte |
|---|---|---|
| Modelo | ¿Qué modelo genera las respuestas y cómo se accede? | Gemini mediante API, con la clave en el archivo `.env` |
| Vector store | ¿Dónde viven los documentos indexados? | Chroma persistido en la carpeta `indice/` |
| Orquestación | ¿Qué coordina los pasos de cada consulta? | Recuperación, filtro de inyección y generación con citas; aprobación humana con LangGraph |
| Exposición | ¿Cómo se usa el sistema desde fuera? | Servicio FastAPI con un endpoint de consulta |
| Empaquetado | ¿Cómo se ejecuta en otro equipo? | Imagen Docker con el índice montado como volumen |

**El diagrama:**
- Una caja por componente y una flecha por cada flujo de datos.
- Entre **cinco y ocho cajas**, cada flecha nombrada con lo que viaja por ella ("pregunta", "fragmentos con fuente").
- Muestra **dónde queda la frontera del contenedor y dónde se guarda la clave**.
- Se exporta como `docs/diagrama_arquitectura.png` y se referencia en la sección 3 con la línea `Diagrama: docs/diagrama_arquitectura.png`.

**Regla clave: los nombres del texto coinciden exactamente con los rótulos del diagrama.** Si el texto dice "Chroma", la caja dice "Chroma", no "base de datos vectorial" ni "ChromaDB". Un rótulo puede añadir una aclaración entre paréntesis, pero el nombre propio es el mismo:

| Decisión | Nombre en el texto | Rótulo de la caja |
|---|---|---|
| Modelo | Gemini | Gemini (API) |
| Vector store | Chroma | Chroma |
| Orquestación | Orquestación | Orquestación |
| Exposición | FastAPI | Servicio FastAPI |
| Empaquetado | Docker | Contenedor Docker (frontera) |

Antes de exportar, se leen las cinco frases y, para cada nombre, se busca la caja que lo lleva escrito igual. Si alguno falta o difiere, se corrige el texto o el diagrama, nunca se dejan distintos.

#### La ficha completa del ejemplo (secciones 1 a 3)

```markdown
# Ficha de Diseño Funcional

## 1. Problema de negocio
El equipo de soporte de una tienda en línea ficticia responde unas 60 consultas semanales (estimación) sobre devoluciones y envíos buscando a mano en un PDF de 40 páginas. Cada consulta toma cerca de 8 minutos y las respuestas varían según quién conteste. Se espera que cualquier integrante del equipo obtenga una respuesta con su fuente en menos de un minuto.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: El usuario envía una pregunta de texto a un endpoint de consulta y recibe una respuesta en JSON.
- RF-02: Cada respuesta incluye al menos una fuente citada con el nombre del documento.
- RF-03: El servicio consulta el estado de un envío por número de pedido usando datos simulados.
- RF-04: Una persona aprueba o rechaza antes de que se genere un reembolso.
- RF-05: Una interfaz web muestra el historial de conversaciones.
- RF-06: El servicio consulta el sistema de pedidos real de la empresa.
### Requerimientos no funcionales
- RNF-01: El endpoint de consulta responde en menos de 5 segundos en al menos 9 de cada 10 consultas de prueba.
- RNF-02: En los registros de las 10 consultas de prueba, ninguna línea contiene el texto completo de la pregunta ni de los documentos, solo longitudes y conteos.
- RNF-03: El servicio levanta desde cero en un contenedor, siguiendo el README, en menos de 10 minutos.
### Alcance
Imprescindible: RF-01, RF-02, RF-03
Deseable: RF-04
Fuera de alcance: RF-05 (no hay frontend en el programa), RF-06 (requiere sistemas y datos reales)

## 3. Arquitectura de la solución
Diagrama: docs/diagrama_arquitectura.png
- Modelo: Gemini mediante API, con la clave en el archivo .env.
- Vector store: Chroma persistido en la carpeta indice/.
- Orquestación: recuperación, filtro de inyección y generación con citas; aprobación humana con LangGraph.
- Exposición: servicio FastAPI con un endpoint de consulta.
- Empaquetado: imagen Docker con el índice montado como volumen.

## 4. Criterios de aceptación
[PENDIENTE: se completa en el Bloque 34]

## 5. Plan de construcción por hitos
[PENDIENTE: se completa en el Bloque 34]
```

### Paso 5: verificar la ficha con `verificar_ficha.py`

Un script no puede juzgar si el problema es bueno, pero sí comprueba la **forma**: secciones presentes, marcas resueltas, requerimientos con formato, números en los RNF, cada RF en un solo cajón y el diagrama realmente en el repositorio. Va en la raíz, en tres bloques del mismo archivo.

**Bloque 1: reglas y lectura de secciones.**

```python
import os
import re
import sys
import unicodedata

RUTA = "docs/ficha_diseno_funcional.md"
SECCIONES = {
    1: "problema",
    2: "requerimientos",
    3: "arquitectura",
    4: "criterios",
    5: "plan",
}
MAX_IMPRESCINDIBLES = 5
PALABRAS_SOLUCION = [
    "chatbot",
    "rag",
    "modelo",
    "inteligencia artificial",
    "llm",
]


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(
        c for c in sin_tildes if unicodedata.category(c) != "Mn"
    ).lower()


def leer_secciones(texto):
    secciones = {}
    for bloque in re.split(r"(?m)^## ", texto)[1:]:
        encabezado, _, cuerpo = bloque.partition("\n")
        m = re.match(r"(\d)\.", encabezado.strip())
        if m:
            secciones[int(m.group(1))] = (
                normalizar(encabezado),
                cuerpo.strip(),
            )
    return secciones
```

- **`normalizar`** quita tildes (descompone con NFD y descarta las marcas diacríticas, categoría `Mn`) y pasa a minúsculas, para comparar sin depender de cómo se escribió.
- **`leer_secciones`** parte el texto en cada `## ` al inicio de línea y guarda, por número de sección, el encabezado normalizado y el cuerpo. Los `### ` no lo cortan, porque el patrón exige exactamente `## ` seguido de espacio.

**Bloque 2: las comprobaciones.** Devuelve dos listas: **errores**, que impiden aprobar, y **avisos**, que solo llaman la atención.

```python
def verificar(texto):
    errores, avisos = [], []
    secciones = leer_secciones(texto)
    for numero, clave in SECCIONES.items():
        if numero not in secciones or clave not in secciones[numero][0]:
            errores.append(f"falta la seccion {numero} ({clave})")
    for numero in (1, 2, 3):
        if numero in secciones and "[COMPLETAR" in secciones[numero][1]:
            errores.append(
                f"la seccion {numero} todavia tiene marcas [COMPLETAR]"
            )
    if errores:
        return errores, avisos

    problema = normalizar(secciones[1][1])
    for palabra in PALABRAS_SOLUCION:
        if re.search(rf"\b{palabra}\b", problema):
            avisos.append(
                f"el problema menciona la solucion ('{palabra}')"
            )

    req = secciones[2][1]
    rf = dict(re.findall(r"(?m)^- (RF-\d{2}): (.+)$", req))
    rnf = dict(re.findall(r"(?m)^- (RNF-\d{2}): (.+)$", req))
    if len(rf) < 3:
        errores.append(f"hay {len(rf)} RF y se piden al menos 3")
    if len(rnf) < 2:
        errores.append(f"hay {len(rnf)} RNF y se piden al menos 2")
    for rid, texto_rnf in rnf.items():
        if not re.search(r"\d", texto_rnf):
            errores.append(
                f"{rid} no tiene ningun numero: no se puede comprobar"
            )

    cajones = {}
    for nombre in ("Imprescindible", "Deseable", "Fuera de alcance"):
        m = re.search(rf"(?m)^{nombre}:\s*(.*)$", req)
        cajones[nombre] = (
            re.findall(r"RF-\d{2}", m.group(1)) if m else []
        )
        if not m:
            errores.append(f"falta la linea '{nombre}:' en el alcance")
    if not cajones["Imprescindible"]:
        errores.append("el MVP no tiene ningun RF imprescindible")
    n_imp = len(cajones["Imprescindible"])
    if n_imp > MAX_IMPRESCINDIBLES:
        errores.append(
            f"el MVP tiene {n_imp} imprescindibles "
            f"(maximo orientativo: {MAX_IMPRESCINDIBLES})"
        )
    clasificados = [r for lista in cajones.values() for r in lista]
    for rid in clasificados:
        if rid not in rf:
            errores.append(
                f"{rid} aparece en el alcance pero no esta definido"
            )
    for rid in rf:
        veces = clasificados.count(rid)
        if veces != 1:
            errores.append(
                f"{rid} debe estar en exactamente un cajon "
                f"(esta en {veces})"
            )

    arquitectura = secciones[3][1]
    imagenes = re.findall(
        r"docs/[\w\-./]+\.(?:png|jpg|jpeg)", arquitectura
    )
    if not imagenes:
        errores.append(
            "la seccion 3 no referencia ningun diagrama en docs/"
        )
    for ruta in imagenes:
        if not os.path.exists(ruta):
            errores.append(
                f"el diagrama {ruta} no existe en el repositorio"
            )
    return errores, avisos
```

Qué revisa, en orden:

| Comprobación | Resultado si falla |
|---|---|
| Las cinco secciones existen con su número y su palabra clave | Error. Si faltan secciones o hay marcas, **corta aquí** y no revisa lo demás |
| Las secciones 1 a 3 no tienen `[COMPLETAR` | Error |
| El problema no usa palabras de solución (`\b` exige palabra completa, así que "modelos" no cuenta como "modelo") | **Aviso**, no error |
| Al menos 3 RF y 2 RNF con el formato exacto | Error |
| Cada RNF tiene al menos un dígito | Error |
| Existen las tres líneas de alcance, hay al menos un imprescindible y no más de cinco | Error |
| Cada RF del alcance está definido, y cada RF definido está en exactamente un cajón | Error |
| La sección 3 referencia una imagen en `docs/` y el archivo existe | Error |

**Bloque 3: ejecución y código de salida.** Termina con código 1 si hay errores, útil para automatizarlo más adelante.

```python
if __name__ == "__main__":
    if not os.path.exists(RUTA):
        sys.exit(
            f"No existe {RUTA}. "
            "Ejecuta el script desde la raiz del repositorio."
        )
    with open(RUTA, encoding="utf-8") as archivo:
        errores, avisos = verificar(archivo.read())
    for aviso in avisos:
        print("AVISO:", aviso)
    for error in errores:
        print("ERROR:", error)
    if errores:
        print(f"\n{len(errores)} problema(s) por resolver")
        sys.exit(1)
    print("Ficha verificada: secciones 1 a 3 completas")
```

**Primero se ejecuta sobre el esqueleto recién creado.** Debe fallar, y eso confirma que el verificador detecta las marcas pendientes:

```text
$ python verificar_ficha.py
ERROR: la seccion 1 todavia tiene marcas [COMPLETAR]
ERROR: la seccion 2 todavia tiene marcas [COMPLETAR]
ERROR: la seccion 3 todavia tiene marcas [COMPLETAR]

3 problema(s) por resolver
```

Con las secciones completas pero sin el diagrama exportado, el error esperado es:

```text
ERROR: el diagrama docs/diagrama_arquitectura.png no existe en el repositorio

1 problema(s) por resolver
```

Con todo en orden:

```text
Ficha verificada: secciones 1 a 3 completas
```

**Que el verificador pase significa que la ficha está bien armada, no que sea buena.** Un problema vago bien formateado pasa igual. La calidad la juzga la revisión cruzada del Bloque 34, con una pauta de cinco criterios.

### Si algo no sale como esperabas

Una ficha con varios problemas los muestra todos juntos. Este es el resultado de una ficha cuyo problema nombra la solución, con un RNF sin número, siete imprescindibles y un RF repetido en dos cajones:

```text
AVISO: el problema menciona la solucion ('chatbot')
ERROR: RNF-01 no tiene ningun numero: no se puede comprobar
ERROR: el MVP tiene 7 imprescindibles (maximo orientativo: 5)
ERROR: RF-01 debe estar en exactamente un cajon (esta en 2)
3 problema(s) por resolver
```

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `No existe docs/ficha_diseno_funcional.md. Ejecuta el script desde la raiz del repositorio.` | Otra carpeta, o falta crear el esqueleto | Ir a la raíz (la que contiene `docs/`) y, si falta, ejecutar `python crear_ficha.py` |
| `docs/ficha_diseno_funcional.md ya existe: no se sobrescribe para no perder tu trabajo.` | Se ejecutó `crear_ficha.py` con la ficha ya creada | Nada: el trabajo está a salvo. Para empezar de cero, renombrar el archivo antes |
| `ERROR: la seccion N todavia tiene marcas [COMPLETAR]` | Quedó una marca sin reemplazar | Buscar `[COMPLETAR` y reemplazar cada marca, con sus corchetes |
| `ERROR: RNF-01 no tiene ningun numero: no se puede comprobar` | El RNF usa "rápido" o "seguro" | Añadir cifra y conjunto de prueba |
| `ERROR: RF-01 debe estar en exactamente un cajon (esta en 2)` | El RF aparece en dos líneas del alcance, o en ninguna | Dejarlo en una sola línea |
| `ERROR: el MVP tiene 7 imprescindibles (maximo orientativo: 5)` | Todo se marcó como imprescindible | Aplicar la pregunta de la lección 1 y mover a deseable |
| `ERROR: el diagrama docs/diagrama_arquitectura.png no existe en el repositorio` | No se exportó, o tiene otro nombre o carpeta | Exportar el PNG con ese nombre en `docs/`, o corregir la ruta en la sección 3 |
| `AVISO: el problema menciona la solucion ('chatbot')` | El problema nombra la tecnología | Reescribir la sección 1. No impide aprobar, pero conviene corregirlo |
| `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xf1 ...` | La ficha se guardó en otra codificación (por ejemplo ANSI) | "Guardar con codificación" → UTF-8 |

### Cómo se prueba

1. **Ejecutar el verificador** desde la raíz: debe terminar con "Ficha verificada: secciones 1 a 3 completas" y sin líneas `ERROR`.
2. **Revisar los avisos:** si aparece alguno, reescribir el problema hasta que desaparezca, aunque el verificador ya apruebe.
3. **Comprobar el diagrama:** debe mostrar los cinco componentes de la sección 3, con el nombre de cada caja idéntico al del texto.
4. **Probar el alcance con números:** el script de presupuesto con la lista propia debe dejar cada imprescindible dentro del MVP y sin capas obligatorias sin cubrir.
5. **Leer la ficha en voz alta (opcional):** alguien que no conoce el proyecto debe entender, solo con las secciones 1 a 3, qué problema resuelve, qué incluye el MVP y con qué piezas.

### Entrega

```bash
git add docs/ficha_diseno_funcional.md docs/diagrama_arquitectura.png
git add crear_ficha.py verificar_ficha.py
git commit -m "completa secciones 1 a 3 de la ficha de diseno funcional"
git push
```

### Errores frecuentes en esta actividad

- **Escribir la solución en la sección 1.** "Necesito un asistente con RAG" decide la respuesta antes de plantear el problema.
- **Requerimientos que el verificador no reconoce.** "RF1" en vez de "RF-01", o un asterisco en lugar del guion: la línea no cuenta y parecen faltar requerimientos.
- **Marcar como imprescindible algo que exige datos reales.** No se puede probar ni mostrar en la defensa: va a fuera de alcance, con una versión simulada como alternativa.
- **Un diagrama que no coincide con el texto.** Si la sección 3 dice "Chroma" y el diagrama muestra otra base de datos, quien lea no sabrá cuál es la verdadera.
- **Dar la ficha por buena porque el verificador pasó.** El script comprueba la forma; que el problema sea concreto y el alcance realista lo decide la revisión del Bloque 34.

### Qué sigue

En el **Bloque 34** se completan las secciones 4 (criterios de aceptación de cada requerimiento imprescindible) y 5 (plan de construcción por hitos), y un compañero revisa el alcance con una pauta.

---

## Información extra: archivos que crea esta clase

Son los siete archivos que el curso pide crear a lo largo del bloque.

| Archivo | Tipo | Dónde se crea | Qué hace | ¿Se entrega? |
|---|---|---|---|---|
| `presupuesto_alcance.py` | Script de Python | Lección 2, en la carpeta `presupuesto/` | Calcula si el alcance cabe en el tiempo disponible. Multiplica por 1,5 lo que usa tecnología nueva, reserva un 30 % para pruebas y un 20 % para imprevistos, ordena por prioridad y costo, y avisa si falta una capa obligatoria (api, rag o contenedor). La actividad lo reutiliza con la lista de funcionalidades propia | No, es práctica |
| `variante_sin_contenedor.py` | Script de Python | Lección 2, en `presupuesto/` | Importa el script anterior y quita el contenedor de la lista, para mostrar el aviso "capas obligatorias sin cubrir: contenedor" | No, es práctica |
| `variante_horas.py` | Script de Python | Lección 2, en `presupuesto/` | Repite el cálculo con 15 horas en vez de 20. Muestra que un imprescindible puede quedar fuera, y que eso obliga a renegociar | No, es práctica |
| `crear_ficha.py` | Script de Python | Actividad, paso 1, en la raíz del repositorio | Crea el esqueleto de la ficha con sus cinco secciones y las marcas `[COMPLETAR]`. No sobrescribe una ficha que ya existe | **Sí** |
| `docs/ficha_diseno_funcional.md` | Documento Markdown | Actividad, pasos 1 a 4 | Es la ficha de diseño. Se crea con `crear_ficha.py`, y a mano se completan las secciones 1 (problema), 2 (requerimientos y alcance) y 3 (arquitectura). Las secciones 4 y 5 quedan como `[PENDIENTE]` hasta el Bloque 34 | **Sí** |
| `docs/diagrama_arquitectura.png` | Imagen PNG | Actividad, paso 4, dibujado con draw.io o Excalidraw | Es el diagrama de arquitectura: entre 5 y 8 cajas, flechas rotuladas con lo que viaja por ellas, la frontera del contenedor y el lugar donde se guarda la clave. Los nombres de las cajas son idénticos a los de la sección 3 | **Sí** |
| `verificar_ficha.py` | Script de Python | Actividad, paso 5, en la raíz | Revisa la forma de la ficha: las secciones presentes, que no queden marcas sin resolver, el formato de los RF y RNF, que cada RNF tenga un número, que cada RF esté en un solo cajón, que haya como máximo 5 imprescindibles y que el diagrama exista. Termina con código 1 si encuentra errores | **Sí** |

La entrega incluye cuatro archivos: `docs/ficha_diseno_funcional.md`, `docs/diagrama_arquitectura.png`, `crear_ficha.py` y `verificar_ficha.py`. Los tres scripts de `presupuesto/` sirven para practicar el recorte del alcance y no se incluyen en el commit.
