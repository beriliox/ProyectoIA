# Recopilado del curso: Bloques 17 a 23

_Actualizado el 9 de noviembre de 2026._

Este documento junta en un solo lugar las clases que hay hoy en `docs/course/`: del Bloque 17 al 23 (Módulo 2, Unidades 2.2 a 2.4). Cada bloque está resumido con lo esencial: la idea central, el código que importa, la actividad y cómo quedó en este repositorio. El detalle completo (todos los errores, ejemplos e inconsistencias del material) sigue en la guía de cada bloque, enlazada al inicio de cada sección.

La última sección, [§10](#10-python-para-este-proyecto), explica desde cero todos los métodos, dependencias, clases y estructuras de Python que usa el proyecto.

> `analisis_negocio_y_documentacion.md`, que también está en esta carpeta, no es una clase: es un análisis del proyecto hecho hasta el Bloque 16. No se resume aquí.

## Índice

1. [El recorrido en una página](#1-el-recorrido-en-una-página)
2. [Bloque 17: criterio cualitativo y límites de la métrica](#2-bloque-17-criterio-cualitativo-y-límites-de-la-métrica)
3. [Bloque 18: primer chain de tres pasos](#3-bloque-18-primer-chain-de-tres-pasos)
4. [Bloque 19: enrutamiento condicional](#4-bloque-19-enrutamiento-condicional)
5. [Bloque 20: manejo de errores por paso](#5-bloque-20-manejo-de-errores-por-paso)
6. [Bloque 21: primer agente con herramientas](#6-bloque-21-primer-agente-con-herramientas)
7. [Bloque 22: herramienta personalizada y memoria](#7-bloque-22-herramienta-personalizada-y-memoria)
8. [Bloque 23: límites de autonomía y supervisión humana](#8-bloque-23-límites-de-autonomía-y-supervisión-humana)
9. [Diferencias que se repiten entre el curso y este repositorio](#9-diferencias-que-se-repiten-entre-el-curso-y-este-repositorio)
10. [Python para este proyecto](#10-python-para-este-proyecto)

---

## 1. El recorrido en una página

```
Unidad 2.2   B17  ¿Cuánto puedo confiar en mi métrica?   → revisión manual + documento de límites
Unidad 2.3   B18  Encadenar llamadas al modelo            → chain de 3 pasos (plantilla | modelo | parser)
             B19  Elegir el camino según la entrada       → clasificación + RunnableBranch
             B20  Que un fallo no tumbe el flujo          → with_fallbacks + try/except + logging
Unidad 2.4   B21  Que el modelo decida qué hacer          → agente con herramientas (@tool, AgentExecutor)
             B22  Herramientas más claras y memoria       → args_schema + RunnableWithMessageHistory
             B23  Hasta dónde puede actuar solo           → niveles de riesgo, aprobación humana, traza
Unidad 2.5   B24  (siguiente) RAG por dentro
```

| Bloque | Pregunta que responde | Pieza nueva | Archivos en el repo | Estado |
|---|---|---|---|---|
| 17 | ¿Cuándo miente el F1? | Rúbrica de 3 preguntas y documento de límites | `src/precision.py`, `src/revision_manual.py`, `docs/resultados_metricas.json`, `docs/revision_manual.json`, `docs/limites_metricas.md` | Entregado (`0b6b93d`) |
| 18 | ¿Cómo encadeno llamadas? | `PromptTemplate`, `\|`, `StrOutputParser` | `src/cadena_tres_pasos.py`, `tests/test_cadena_tres_pasos.py` | Entregado (`f014f20`) |
| 19 | ¿Cómo elijo una ruta? | `RunnableBranch`, `RunnablePassthrough.assign` | `src/enrutamiento.py`, `tests/test_enrutamiento.py` | Entregado (`7a54874`) |
| 20 | ¿Qué pasa si un paso falla? | `with_fallbacks`, `try/except`, `logging` | `src/enrutamiento.py`, `tests/test_orquestacion.py` | Entregado (`d3440fc`) |
| 21 | ¿Y si el modelo decide? | `@tool`, `create_tool_calling_agent`, `AgentExecutor` | `src/agente_con_herramientas.py` | Entregado (`c7a7284`) |
| 22 | ¿Cómo recuerda la conversación? | `args_schema`, `RunnableWithMessageHistory` | `src/agente_con_memoria.py` | Implementado, sin commit |
| 23 | ¿Hasta dónde actúa solo? | Niveles de riesgo, `esperar_aprobacion`, `registrar_traza` | Todavía ninguno | Sin implementar |

---

## 2. Bloque 17: criterio cualitativo y límites de la métrica

Guía completa: [clase_bloque_17_criterio_cualitativo_y_limites.md](clase_bloque_17_criterio_cualitativo_y_limites.md) · Páginas 15650–15652 · Cierra la Unidad 2.2.

**Idea central.** La métrica del Bloque 16 (`precision`, `cobertura`, `f1`) cuenta palabras en común entre la respuesta del modelo y una referencia. Eso falla en casos conocidos, así que hay que **leer una muestra a mano con una rúbrica fija** y dejar por escrito **qué no mide** la métrica.

**Los tres modos de falla**

| Modo de falla | Qué pasa | Ejemplo |
|---|---|---|
| Sinónimos | Una respuesta correcta dicha con otras palabras puntúa bajo | "el auto es veloz" vs. "el vehículo es rápido" da 0,5 |
| Dato equivocado | Una cifra incorrecta es "una palabra más": el puntaje casi no baja | "1989" en vez de "1991" |
| Negación ausente | Sin el "no", el sentido se invierte, pero el puntaje casi no cambia | "sí requiere" vs. "no requiere" |

**La rúbrica** (igual para todos los casos, siempre con una nota que explique el porqué):

| Pregunta | Respuestas |
|---|---|
| Corrección factual: ¿los datos verificables coinciden con la referencia? | sí / no / parcialmente |
| Completitud: ¿cubre todo lo que cubre la referencia? | sí / no / parcialmente |
| Contradicción: ¿afirma lo contrario de algo de la referencia? | sí / no |

**Qué casos revisar:**

```python
peores_casos = sorted(resultados, key=lambda r: r["f1"])
muestra_para_revisar = peores_casos[:5] + peores_casos[-5:]   # 5 peores + 5 mejores
```

Revisar solo los F1 bajos deja fuera los **falsos positivos**: respuestas con F1 alto que igual están mal. Son los más peligrosos, porque el número dice que todo está bien.

**El documento de límites** tiene cuatro secciones: *Qué mide*, *Modos de falla conocidos* (cada uno con un ejemplo concreto), *Muestra revisada* (cuántos casos, cómo se eligieron y la fecha) y *Recomendación de uso*. Debe caber en una pantalla y vivir junto al código.

**Actividad [Core].** Al menos 20 respuestas con su métrica, al menos 10 revisadas a mano con la rúbrica y una nota, y el documento de límites.

**En este repositorio:**
- `src/precision.py` genera 20 casos de Fonasa y del Registro Social de Hogares y los guarda en `docs/resultados_metricas.json`.
- `src/revision_manual.py` guía la revisión de los 10 casos por consola y la guarda en `docs/revision_manual.json`.
- El documento es `docs/limites_metricas.md`.

Regla para este dominio: **toda respuesta con montos, porcentajes del Registro Social de Hogares, tramos o plazos se revisa a mano**, porque son justo los datos que el F1 no distingue.

---

## 3. Bloque 18: primer chain de tres pasos

Guía completa: [clase_bloque_18_chain_tres_pasos.md](clase_bloque_18_chain_tres_pasos.md) · Páginas 15653–15655 · Abre la Unidad 2.3.

**Idea central.** Tu cliente propio (`consultar_modelo`) hace bien **una** llamada. Para encadenar varias, donde la respuesta de una alimenta el prompt de la siguiente, LangChain ofrece piezas que se unen con `|`: la salida de una es la entrada de la siguiente.

| Pieza de LangChain | Qué hace | Equivalente en tu cliente |
|---|---|---|
| `PromptTemplate` | Plantilla con huecos `{variable}` | Las f-strings con que armabas el prompt |
| `ChatGoogleGenerativeAI` | Habla con Gemini | `consultar_modelo` / `enviar_peticion` |
| `StrOutputParser` | Convierte la respuesta en un `str` | `extraer_texto` |
| `\|` | Conecta las piezas | Pasar variables a mano entre llamadas |

**`temperature`:** con `0`, las respuestas son casi idénticas ante el mismo prompt (útil para clasificar o extraer). Cerca de `1`, son más variadas (útil para redactar o generar ideas).

**Código esencial** (`src/cadena_tres_pasos.py`):

```python
def construir_cadena(modelo):
    extraer = plantilla_extraer | modelo | StrOutputParser()
    redactar = plantilla_redactar | modelo | StrOutputParser()
    revisar = plantilla_revisar | modelo | StrOutputParser()

    return (
        extraer
        | (lambda resultado: {"situacion": resultado})   # "pegamento" entre pasos
        | redactar
        | (lambda resultado: {"borrador": resultado})
        | revisar
    )
```

- **El "pegamento":** cada paso devuelve un `str`, pero el siguiente espera un diccionario con la clave de su hueco (`{situacion}`, `{borrador}`). La `lambda` arma ese diccionario.
- **El modelo entra como parámetro**, para poder reemplazarlo por uno falso en las pruebas.
- **Tres pasos son tres llamadas:** tres veces el costo y tres oportunidades de un error 429 (límite de uso).

**Probar sin gastar tokens.** Se usa un modelo falso que devuelve `AIMessage` reales, uno por llamada. La prueba verifica que hubo exactamente tres llamadas y que cada paso recibió la salida del anterior.

**Actividad.** Al menos tres `PromptTemplate`, cada uno con una responsabilidad propia, conectados con `|`, y una corrida real con un caso del proyecto.

**Errores típicos:**
- La lambda arma una clave distinta del hueco de la plantilla: aparece un `KeyError`.
- Olvidar `StrOutputParser` en un paso intermedio: **no da error**, pero pega `content='...' additional_kwargs=...` dentro del siguiente prompt.
- Tres pasos que no dependen uno del otro: son tres llamadas sueltas, no una chain.

**En este repositorio.** La chain extrae la situación de la persona, redacta una orientación sin pedir RUT y revisa el tono, marcando `[VERIFICAR]` después de cada monto, porcentaje o tramo. La prueba está en `tests/test_cadena_tres_pasos.py`.

---

## 4. Bloque 19: enrutamiento condicional

Guía completa: [clase_bloque_19_enrutamiento_condicional.md](clase_bloque_19_enrutamiento_condicional.md) · Páginas 15656–15658.

**Idea central.** La chain del Bloque 18 hace siempre lo mismo. Aquí el camino **depende del tipo de entrada**: un paso clasifica el mensaje y un `RunnableBranch` elige la ruta.

```
{"mensaje": "..."} ─► assign(categoria=clasificación) ─► {"mensaje": "...", "categoria": "queja"}
                                                              │
                                    RunnableBranch ───────────┤
                                       ├─ categoria == "queja"      → cadena_queja
                                       ├─ categoria == "sugerencia" → cadena_sugerencia
                                       └─ (por defecto)             → cadena_pregunta
```

**Código esencial** (`src/enrutamiento.py`):

```python
def construir_paso_clasificacion(modelo):
    return plantilla_clasificacion | modelo | StrOutputParser() | (lambda texto: texto.strip().lower())

bifurcacion = RunnableBranch(
    (lambda x: x["categoria"] == "queja", cadena_queja),
    (lambda x: x["categoria"] == "sugerencia", cadena_sugerencia),
    cadena_pregunta,                       # ruta por defecto: va sin condición
)

cadena = RunnablePassthrough.assign(categoria=paso_clasificacion) | bifurcacion
```

- **Normalizar antes de comparar.** El modelo puede responder `"Queja \n"`. `.strip().lower()` lo deja en `"queja"`. Ojo: `.strip()` no quita un punto final.
- **`RunnableBranch`** prueba las condiciones de arriba hacia abajo y ejecuta **la primera verdadera**. Si ninguna lo es, usa la última, que no lleva condición.
- **`RunnablePassthrough.assign`** agrega la clave `categoria` **sin perder** el `mensaje`, que cada ruta necesita para su prompt.

**Cómo se prueba cada ruta.**
- El código se envuelve en funciones que **reciben sus piezas** (`construir_cadena_con_enrutamiento(paso_clasificacion, cadena_queja=None, ...)`).
- En la prueba se reemplaza la clasificación completa por un mock (`clasificacion_falsa.return_value = "queja"`) y se confirma que corrió la ruta esperada.
- El piso mínimo: una prueba por condición, una por la ruta por defecto (con una categoría inventada) y una por la normalización.

**En este repositorio.** `src/enrutamiento.py` clasifica mensajes sobre Fonasa y el Registro Social de Hogares en pregunta, queja o sugerencia. `tests/test_enrutamiento.py` tiene 5 pruebas: queja, sugerencia, pregunta, categoría desconocida y normalización. El curso trae 4, porque no prueba `sugerencia`.

---

## 5. Bloque 20: manejo de errores por paso

Guía completa: [clase_bloque_20_manejo_de_errores_por_paso.md](clase_bloque_20_manejo_de_errores_por_paso.md) · Páginas 15659, 15699 y 15700 · Cierra la Unidad 2.3.

**Idea central.** Si cualquier paso lanza una excepción (por ejemplo, un error de red), el flujo completo se detiene sin responder. Se protege en dos capas que se complementan:

| Técnica | Dónde va | Para qué |
|---|---|---|
| `.with_fallbacks([...])` | En un paso puntual | Ese paso tiene una alternativa razonable y el resto sigue normal |
| `try/except` alrededor de `.invoke()` | Alrededor de toda la chain | Red de seguridad para lo que no anticipaste |

**Código esencial** (`src/enrutamiento.py`):

```python
def fallback_con_log(x):
    logger.warning("La ruta de queja falló, se usa la respuesta de respaldo. Error: %s", x.get("error"))
    return RESPUESTA_GENERICA

def construir_cadena_queja_segura(cadena_queja):
    return cadena_queja.with_fallbacks([RunnableLambda(fallback_con_log)], exception_key="error")

def procesar_mensaje_seguro(cadena, mensaje):
    try:
        return cadena.invoke({"mensaje": mensaje})
    except Exception:
        logger.exception("Error procesando mensaje")   # registra el error con su traceback
        return RESPUESTA_ERROR
```

- **El fallback recibe la misma entrada** que el paso principal. Con `exception_key="error"`, recibe además el error en `x["error"]`.
- **Puede haber varios fallbacks**, que se prueban en orden: del más parecido al camino normal (otro modelo) al más básico (un texto fijo).
- **`with_fallbacks` solo reacciona a excepciones, no a demoras.** Para que una demora cuente como error, se usa `timeout=` en el modelo.
- **`logging` en vez de `print`:** agrega un nivel de severidad y puede escribir a un archivo. `logger.exception` guarda además el traceback.
- **Manejar un error no es ocultarlo.** Cada fallo debe dar una respuesta razonable **y** quedar registrado.

**El checklist de orquestación**, con al menos dos verificaciones por pieza:

| Pieza | Qué se revisa |
|---|---|
| Clasificación | Siempre devuelve una categoría esperada, ya normalizada; un texto vacío o ambiguo no la rompe |
| Bifurcación | Cada condición tiene su prueba, y la ruta por defecto también |
| Cada ruta | Usa un prompt realmente distinto; tiene su `with_fallbacks` o la cubre el `try/except` |
| Flujo completo | Un fallo en cualquier paso no deja sin respuesta; el resultado se entiende incluso en el peor caso |

**Cómo se prueba un fallo:**
- **Para el fallback:** se fuerza el error con un `RunnableLambda` **real** que lanza una excepción. Con un `MagicMock` genérico, el fallback podría no ejecutarse nunca.
- **Para el `try/except`:** se hace fallar la clasificación con `clasificacion_falsa.side_effect = ConnectionError("simulado")`. Ese fallo ocurre antes de elegir una ruta, así que ningún fallback lo cubre.

**En este repositorio.**
- `tests/test_orquestacion.py` tiene 4 pruebas. Una de ellas usa `caplog` para confirmar que el error quedó registrado.
- Los avisos y errores van a `errores.log`, que git ignora gracias a la regla `*.log` de `.gitignore`.

---

## 6. Bloque 21: primer agente con herramientas

Guía completa: [clase_bloque_21_primer_agente_con_herramientas.md](clase_bloque_21_primer_agente_con_herramientas.md) · Páginas 15701–15703 · Abre la Unidad 2.4.

**Idea central.** En una chain, **tú** defines el camino. En un agente, **el modelo decide** en tiempo de ejecución qué herramienta usar, entre las que le diste. Sigue el patrón **ReAct**: razonar, actuar (llamar a una herramienta) y observar el resultado, repetido hasta poder responder.

| | Chain (B18–B20) | Agente (B21) |
|---|---|---|
| Quién define el camino | Tú | El modelo |
| Número de pasos | Fijo | Variable |
| Costo | Conocido de antemano | Un rango, según cuántas vueltas dé |

**Cuándo no usar un agente:** si el camino es siempre el mismo, si necesitas responder en un tiempo acotado, o si hay pocos caminos y los conoces todos. En esos casos, un `RunnableBranch` es más barato y más fácil de probar.

**Código esencial** (`src/agente_con_herramientas.py`, abreviado):

```python
@tool
def calcular_ingreso_por_integrante(ingreso_hogar: int, integrantes: int) -> str:
    """Calcula el ingreso mensual promedio por integrante del hogar, en CLP.
    Úsala cuando el usuario entregue el ingreso total del hogar y cuántas personas lo integran."""
    ...

prompt = ChatPromptTemplate.from_messages([
    ("system", instrucciones),
    ("human", "{entrada}"),
    MessagesPlaceholder("agent_scratchpad"),   # aquí se anotan las herramientas usadas en este turno
])

agente = create_tool_calling_agent(llm=modelo, tools=herramientas, prompt=prompt)
ejecutor = AgentExecutor(agent=agente, tools=herramientas, return_intermediate_steps=True, max_iterations=4)

resultado = ejecutor.invoke({"entrada": "Somos 3 y entran 900000 pesos, ¿cuánto es por persona?"})
for accion, observacion in resultado["intermediate_steps"]:
    print(accion.tool, accion.tool_input, "->", observacion)
```

**Reglas para las herramientas:**
- **El docstring es lo que lee el modelo.** Debe decir *cuándo* usar la herramienta, no solo qué hace.
- **Las anotaciones de tipo** (`ingreso_hogar: int`) le dicen al modelo qué formato pasar.
- **Siempre devolver `str`.** El agente razona sobre texto.
- **Capturar los errores dentro de la herramienta** y devolverlos como texto. Así el agente puede seguir razonando.
- **Dos herramientas no deben parecerse**, porque el agente elegiría entre ellas de forma inconsistente.
- **Verificar con `intermediate_steps`, no con la respuesta final.** Una respuesta que suena bien puede haber acertado por casualidad. Una pregunta general debería dejar `intermediate_steps == []`.

**Dependencia nueva.** Desde LangChain 1.x, `AgentExecutor` y `create_tool_calling_agent` viven en el paquete **`langchain-classic`**.

**Actividad.** Al menos dos herramientas propias, el agente con `return_intermediate_steps=True` y al menos dos pruebas manuales, una por herramienta.

**En este repositorio.** El agente tiene dos herramientas, `consultar_tramite` y `calcular_ingreso_por_integrante`.
- `probar()` imprime la traza y extrae el texto cuando Gemini responde con una lista de bloques.
- El `__main__` es un bucle interactivo: escribes preguntas hasta escribir "salir".
- Se verificó con Gemini real:
  - Una pregunta sobre Fonasa usó `consultar_tramite`.
  - Un cálculo usó `calcular_ingreso_por_integrante`.
  - Un saludo no usó ninguna herramienta.

---

## 7. Bloque 22: herramienta personalizada y memoria

Guía completa: [clase_bloque_22_herramienta_personalizada_y_memoria.md](clase_bloque_22_herramienta_personalizada_y_memoria.md) · Páginas 15704–15706.

**Idea central.** El agente del Bloque 21 tiene dos límites:
1. Sus herramientas no describen cada parámetro por separado.
2. Cada `invoke()` empieza de cero. Si preguntas "¿y si fuéramos 4?", no sabe de qué hablas.

Se resuelven con `args_schema` y con memoria por sesión.

**`args_schema`: una descripción y una validación por parámetro**

```python
class ArgumentosConsultaTramite(BaseModel):
    institucion: str = Field(description="Solo el nombre de la institución, 'Fonasa' o 'Registro Social de Hogares'...")
    incluir_canal: bool = Field(default=False, description="Si es True, incluye dónde se realiza el trámite.")

@tool("consultar_tramite", args_schema=ArgumentosConsultaTramite)
def consultar_tramite(institucion: str, incluir_canal: bool = False) -> str:
    ...
```

- **Validación previa:** Pydantic revisa los argumentos **antes** de ejecutar la función. Un valor del tipo equivocado lanza `ValidationError`.
- **El nombre explícito** (`"consultar_tramite"`) es el que aparece en la traza.
- **Cuándo no conviene:** en herramientas de un solo parámetro basta con el tipo y un buen docstring.
- **Cómo se llama:** una herramienta decorada se invoca con `.invoke({...})`, no como una función común.

**Memoria por sesión**

```python
historiales = {}

def obtener_historial(session_id: str):
    if session_id not in historiales:
        historiales[session_id] = InMemoryChatMessageHistory()
    return historiales[session_id]

agente_con_memoria = RunnableWithMessageHistory(
    ejecutor_agente | RunnableLambda(lambda r: {**r, "output": extraer_texto(r["output"])}),
    obtener_historial,
    input_messages_key="entrada",          # coincide con {entrada} del prompt
    history_messages_key="chat_history",   # coincide con MessagesPlaceholder("chat_history")
    output_messages_key="output",
)

config = {"configurable": {"session_id": "ciudadano_456"}}
agente_con_memoria.invoke({"entrada": "¿Qué trámite hago en Fonasa?"}, config)
```

- **Orden del prompt:** `chat_history` va **antes** del mensaje humano y `agent_scratchpad` **después**.
- **Costo:** cada turno reenvía todo el historial, así que una conversación larga cuesta más por turno.
- **Límites de esta memoria:**
  - Vive en la RAM: se pierde al reiniciar.
  - Crece sin límite: hay que cerrar las sesiones.
  - Recuerda la conversación, pero no reemplaza el estado real del sistema.
- **Error silencioso:** si `input_messages_key` no coincide con la clave de la entrada, el agente responde normal pero el historial queda vacío. Para detectarlo, revisa que `len(obtener_historial(sid).messages)` crezca en cada turno.
- **Aviso esperado:** aparece `LangChainDeprecationWarning`, porque LangChain recomienda LangGraph. Es un aviso, no un error.

**Checklist de cierre:**
1. Cada herramienta con más de un parámetro tiene `args_schema`.
2. El prompt tiene `chat_history` y `agent_scratchpad` en su lugar.
3. Una conversación de dos turnos usa información del primero.
4. **Dos `session_id` distintos no comparten historial.** Esta prueba no es opcional: si falla, los datos de una persona se filtran a otra.

**En este repositorio.**
- `src/agente_con_memoria.py` sigue la estructura de `agente_con_memoria_course.py`.
- Incluye un arreglo que el curso no menciona. Gemini devuelve `output` como una lista de bloques, y sin convertirlo a texto el segundo turno falla con `Message dict must contain 'role' and 'content'`.
- Las dos pruebas de memoria pasan con Gemini real.
- **Pendiente:** `calcular_ingreso_por_integrante` tiene dos parámetros y todavía no tiene `args_schema` (punto 1 del checklist).

---

## 8. Bloque 23: límites de autonomía y supervisión humana

Guía completa: [clase_bloque_23_limites_de_autonomia_y_supervision.md](clase_bloque_23_limites_de_autonomia_y_supervision.md) · Páginas 15707–15709 · Cierra la Unidad 2.4.

**Idea central.** Con un agente, quien decide invocar una acción es el modelo, con margen para equivocarse. Hay que decidir qué herramientas pueden actuar solas, cuáles necesitan aprobación humana y cómo se revisa después lo que hizo.

**Tres niveles de riesgo**

| Nivel | Tipo | Ejemplos | Peor caso |
|---|---|---|---|
| 🟢 Bajo | Solo lectura | Consultar, buscar, calcular | Una respuesta equivocada |
| 🟡 Medio | Escritura reversible | Guardar una nota, actualizar una preferencia | Un error que se corrige después |
| 🔴 Alto | Irreversible o con impacto económico | Reembolsar, enviar un correo | Un daño que no siempre se puede deshacer |

**Aprobación humana con límite de tiempo** (solo para herramientas de riesgo alto):

```python
def esperar_aprobacion(mensaje: str, tiempo_limite_segundos: int = 300) -> bool:
    print(mensaje)
    listo, _, _ = select.select([sys.stdin], [], [], tiempo_limite_segundos)
    if not listo:
        return False                      # sin respuesta a tiempo: NO se aprueba
    return sys.stdin.readline().strip().lower() == "s"
```

- **Ante un timeout, la opción segura es "no aprobado".** Un timeout que aprueba anula la supervisión.
- **No todo necesita aprobación.** Si se pide para todo, quien aprueba deja de leer y aprueba por costumbre.
- **`registrar_aprobacion`** guarda quién decidió qué y cuándo, se apruebe o no.
- **Plataforma:** `select()` sobre `stdin` funciona en macOS y Linux, desde una terminal real.

**La traza de decisión, guardada para revisarla después.** `registrar_traza(session_id, entrada, resultado)` escribe una línea JSON por interacción en `trazas_agente.jsonl`, con la entrada, las herramientas usadas con sus argumentos y observaciones, y la respuesta final. Se buscan tres patrones:
- La misma herramienta repetida seguido.
- Una herramienta de riesgo alto sin aprobación registrada.
- Una respuesta final que no sale de ninguna observación (el agente la inventó).

`marcar_repeticiones_sospechosas()` hace una primera pasada automática; **el criterio final sigue siendo humano**.

**Actividad [Core].** Un documento Markdown con los límites de autonomía del agente **real**, respaldado por una traza real. Tiene cuatro secciones:
1. Herramientas por riesgo, cada una con su consecuencia concreta.
2. Cuáles requieren aprobación y por qué.
3. Qué se revisa en la traza y cada cuánto.
4. Un plan concreto y en orden ante un comportamiento inesperado.

**En este repositorio (pendiente).**
- Las dos herramientas de `agente_con_memoria.py` son de **riesgo bajo**, así que hoy ninguna requiere aprobación. Eso es correcto y el documento debe decirlo así.
- Antes de generar trazas, conviene agregar `*.jsonl` a `.gitignore`: guardan lo que escribe cada persona.

---

## 9. Diferencias que se repiten entre el curso y este repositorio

| En el curso | En este repositorio | Por qué |
|---|---|---|
| `GEMINI_API_KEY` o `GOOGLE_API_KEY` | `API_KEY`, pasada explícitamente con `api_key=API_KEY` | Es la única variable del `.env`. Si no se pasa explícita, aparece "API key required" |
| `gemini-3.8-flash`, `gemini-2.0-flash` | `gemini-3.1-flash-lite` en los archivos con LangChain | Es el modelo que se usa en `src/` |
| `from enrutamiento import ...` | `from src.enrutamiento import ...` | Las pruebas viven en `tests/`, y `pytest.ini` agrega la raíz del proyecto a la ruta de imports |
| `modelo_falso.invoke.return_value` | `modelo_falso.return_value` | Dentro de una chain, LangChain llama al mock como una función, no con `.invoke()` |
| `resultado["output"]` como texto | `extraer_texto(resultado["output"])` | Gemini a veces devuelve una lista de bloques `{"type": "text", ...}` |
| Código sin indentación o con tabulaciones mezcladas | Reindentado con espacios | Copiado tal cual, lanza `IndentationError` |
| `langchain-classic` instalado aparte | Instalado en `venv/`, pero **falta en `requirements.txt`** | Quien clone el repositorio tendrá `ModuleNotFoundError` |

El nombre del modelo tampoco es uniforme dentro del proyecto:
- `cliente.py` usa `gemini-3.5-flash`.
- `consumir_gemini.py` usa `gemini-3.6-flash`.
- `consistencia.py` usa `gemini-3.5-flash-lite`.
- Los archivos con LangChain usan `gemini-3.1-flash-lite`.

---

## 10. Python para este proyecto

Esta sección explica, desde cero, todo lo de Python que aparece en `src/` y `tests/`. Cada concepto trae un ejemplo sacado del proyecto y el archivo donde aparece. El proyecto usa **Python 3.14**.

### 10.1 Cómo está armado el proyecto

```
ProyectoIA/
├── .env                  # tu API_KEY. Es secreto: git lo ignora y nunca se sube
├── .env.example          # plantilla de .env sin secretos, para quien clone el repo
├── .gitignore            # lo que git no debe subir: venv/, .env, __pycache__/, *.log
├── requirements.txt      # lista de dependencias con su versión exacta
├── pytest.ini            # configuración de las pruebas
├── README.md             # cómo instalar y usar el proyecto
├── venv/                 # entorno virtual con las librerías instaladas (no se sube)
├── src/                  # el código
│   ├── prompts/banco.py  # banco de prompts con respuesta en JSON
│   └── *.py              # un archivo por tema (ver §10.18)
├── tests/                # pruebas automáticas, una por archivo test_*.py
└── docs/                 # resultados, decisiones y guías del curso
```

`src/.gitkeep` y `tests/.gitkeep` son archivos vacíos: git no guarda carpetas vacías, y ese archivo sirve para que la carpeta exista en el repositorio.

`__pycache__/` aparece solo: es donde Python guarda versiones compiladas de tus archivos para cargarlos más rápido. Se ignora.

### 10.2 Entorno virtual, `pip` y `requirements.txt`

- **Entorno virtual (`venv/`):** una copia de Python solo para este proyecto. Las librerías que instalas quedan ahí y no se mezclan con las de otros proyectos.
  - Se crea con `python3 -m venv venv`.
  - Se activa con `source venv/bin/activate`. Sabes que está activo porque la terminal muestra `(venv)`.
  - Sin activarlo, puedes usar directamente `venv/bin/python`.
- **`pip`:** el instalador de librerías.
  - `pip install -r requirements.txt` instala todo lo que lista el archivo.
  - `pip freeze > requirements.txt` guarda lo que tienes instalado, con versión exacta (`langchain==1.4.8`). Así otra persona instala exactamente lo mismo.
- **`ModuleNotFoundError: No module named '...'`** casi siempre significa que el entorno virtual no está activo o que falta instalar el paquete.

### 10.3 Ejecutar archivos y pruebas

| Qué quieres hacer | Comando |
|---|---|
| Ejecutar un archivo | `python src/enrutamiento.py` |
| Correr todas las pruebas | `python -m pytest` |
| Correr un solo archivo de pruebas | `python -m pytest tests/test_enrutamiento.py` |
| Correr las pruebas cuyo nombre contiene una palabra | `python -m pytest -k fallback` |
| Ver menos detalle | agregar `-q` |

Qué hace cada línea de `pytest.ini`:

```ini
[pytest]
pythonpath = .                 # agrega la raíz del proyecto a la ruta de imports: permite "from src.x import y"
testpaths = tests              # busca pruebas solo en tests/
filterwarnings =               # oculta avisos de deprecación que vienen de librerías, no de tu código
    ignore::DeprecationWarning:langsmith.*
    ignore::DeprecationWarning:google.genai.*
```

> **Problema actual.** `python -m pytest` falla al cargar `tests/test_cliente.py` con `ModuleNotFoundError: No module named 'consumir_gemini'`.
> - **Causa:** `src/cliente.py` importa con `from consumir_gemini import ...`, sin el prefijo `src.`, y con `pythonpath = .` Python no encuentra ese módulo.
> - **Solución:** cambiar la línea a `pythonpath = . src`. Se verificó que así pasan las 19 pruebas.
> - **Mientras tanto:** las otras 12 pruebas pasan con `python -m pytest --ignore=tests/test_cliente.py`.

### 10.4 Módulos e imports

Cada archivo `.py` es un **módulo**, y una carpeta con módulos es un **paquete**. Para usar algo de otro módulo, se importa:

| Forma | Ejemplo del proyecto | Qué hace |
|---|---|---|
| `import modulo` | `import json` → `json.dump(...)` | Trae el módulo entero; se usa con `modulo.nombre` |
| `from modulo import nombre` | `from collections import Counter` | Trae solo ese nombre; se usa directo |
| Varios nombres | `from langchain_core.runnables import (RunnableBranch, RunnableLambda)` | Los paréntesis permiten repartir la lista en varias líneas |
| `from modulo import *` | `from pipeline_limpieza import *` (en `precision.py`) | Trae **todo**. Conviene evitarlo: después no se sabe de dónde viene cada nombre |
| Desde un paquete | `from src.enrutamiento import procesar_mensaje_seguro` (en las pruebas) | `src` es la carpeta y `enrutamiento` el archivo |

**Importar un módulo ejecuta todo su código "suelto"**, el que no está dentro de una función. Por eso existe esta guardia:

```python
if __name__ == "__main__":
    modelo = ChatGoogleGenerativeAI(...)   # solo corre si ejecutas ESTE archivo
```

- `__name__` es una variable que Python crea en cada módulo.
- Vale `"__main__"` cuando ejecutas el archivo directamente (`python src/enrutamiento.py`).
- Vale el nombre del módulo (`"src.enrutamiento"`) cuando otro archivo lo importa. Por ejemplo, `pytest` importa así los módulos que prueba.
- Así, las pruebas pueden importar funciones sin llamar a la API ni gastar cuota.

> `precision.py`, `evaluacion_modelos.py`, `pipeline_texto.py`, `consistencia.py` y `bifurcacion.py` no tienen esta guardia: importarlos llama a Gemini de inmediato. Por eso no se pueden probar con `pytest` sin gastar cuota.

### 10.5 Variables, tipos básicos y operadores

| Tipo | Qué guarda | Ejemplo del proyecto |
|---|---|---|
| `str` | Texto | `MODELO = "gemini-3.5-flash"` |
| `int` | Número entero | `intentos = 3` |
| `float` | Número con decimales | `COSTO_POR_1000_TOKENS = 0.002` |
| `bool` | `True` o `False` | `incluir_canal: bool = False` |
| `None` | "No hay valor" | `response_schema=None` |

**Operadores que aparecen:**

| Operador | Significado | Ejemplo |
|---|---|---|
| `+ - * /` | Aritmética. `/` siempre da `float` | `costo = 500 + (peso_kg * 120)` |
| `//` | División entera (descarta decimales) | `ingreso_hogar // integrantes` → `900000 // 4 = 225000` |
| `**` | Potencia | `2 ** (intento - 1)` → 1, 2, 4… |
| `== != < <= > >=` | Comparación | `respuesta.status_code >= 500` |
| `in` / `not in` | "¿Está dentro de…?" | `if session_id not in historiales:` |
| `and or not` | Lógica | `if ingreso_hogar <= 0 or integrantes <= 0:` |

**Valores "falsos".** En un `if`, se consideran falsos `None`, `0`, `""` (texto vacío), `[]` (lista vacía) y `{}` (diccionario vacío). Así funcionan:
- `if not API_KEY:` detecta que la variable de entorno no existe.
- `if not pasos:` detecta que el agente no usó herramientas.
- `cadena_queja or RunnablePassthrough()` significa "usa `cadena_queja` si te la pasaron; si es `None`, usa la otra".

**Constantes.** Los nombres en MAYÚSCULAS (`URL_BASE`, `TRAMITES`, `RESPUESTA_GENERICA`) indican "este valor no debería cambiar". Es una convención: Python no lo impide.

### 10.6 Textos (`str`)

| Método u operación | Qué hace | Ejemplo del proyecto |
|---|---|---|
| `.strip()` | Quita espacios y saltos de línea al inicio y al final | `texto.strip().lower()` en la clasificación |
| `.lower()` | Pasa a minúsculas | `entrada.lower() == "salir"` |
| `.casefold()` | Como `.lower()`, pero más estricta para comparar | `consulta.strip().casefold()` en `consultar_tramite` |
| `.split()` | Corta el texto en una lista de palabras | `texto_limpio.split()` en `tokenizar` |
| `"separador".join(lista)` | Une una lista de textos con un separador | `", ".join(tramite["nombre"] for ...)` |
| `.endswith("x")` | ¿Termina con "x"? | En `tests/test_cadena_tres_pasos.py` |
| `"=" * 70` | Repite el texto | Las líneas separadoras de los `print` |
| `\n` | Salto de línea dentro de un texto | `"...\n\n{mensaje}"` |

**f-strings:** un texto con `f` delante, donde lo que va entre `{}` se reemplaza por su valor.

```python
print(f"Latencia: {latencia:.2f} segundos")      # :.2f → 2 decimales: 7.28
print(f"Coincidencia: {pct_proc:.1%}")            # :.1% → porcentaje con 1 decimal: 66.7%
print(f"costo estimado: ${costo_estimado:.5f}")   # 5 decimales
```

**Concatenación implícita.** Dos textos seguidos dentro de paréntesis se unen solos. Sirve para escribir prompts largos en varias líneas (`instrucciones` en los agentes):

```python
instrucciones = (
    "Eres un asistente de orientación... "
    "Responde en español, con lenguaje sencillo. "
)
```

**Otros tipos de texto:**
- **Triples comillas (`"""..."""`):** texto de varias líneas. Se usan para los *docstrings* (§10.9).
- **`r"..."` (texto *raw*):** no interpreta las `\`. Se usa en las expresiones regulares (§10.13).

### 10.7 Colecciones: listas, diccionarios, tuplas y conjuntos

**Lista (`list`):** una secuencia ordenada que se puede modificar.

```python
latencias = []                                      # lista vacía
latencias.append(latencia)                          # agrega al final
len(resultados)                                     # cuántos elementos tiene
herramientas = [consultar_tramite, calcular_ingreso_por_integrante]
peores_casos[:5]                                    # los 5 primeros
peores_casos[-5:]                                   # los 5 últimos
peores_casos[:5] + peores_casos[-5:]                # + une dos listas
datos["candidates"][0]                              # [0] = el primer elemento
```

**Diccionario (`dict`):** pares **clave → valor**. Es la estructura más usada del proyecto: el `body` de la petición a Gemini, las entradas de las chains (`{"mensaje": ...}`), `TRAMITES` y los resultados.

```python
TRAMITES = {"F01": {"nombre": "Fonasa", ...}, "R01": {...}}   # diccionarios anidados

TRAMITES["F01"]["nombre"]                 # leer: lanza KeyError si la clave no existe
uso.get("thoughtsTokenCount", 0)          # leer con valor por defecto si no existe
historiales[session_id] = InMemoryChatMessageHistory()        # agregar o reemplazar
for codigo, tramite in TRAMITES.items():  # recorrer clave y valor a la vez
for tramite in TRAMITES.values():         # recorrer solo los valores
historiales.pop(session_id, None)         # quitar sin fallar si no existe
```

**Desempaquetar con `**`.** Copia todas las claves de un diccionario dentro de otro:

```python
resultados.append({"id": 1, "consulta": consulta, **metricas})  # agrega precision, cobertura y f1
{**r, "output": extraer_texto(r["output"])}                     # copia r y reemplaza "output"
```

**Tupla (`tuple`):** como una lista, pero no se puede modificar. Se escribe con paréntesis.

```python
casos = [("¿Cuántos tramos tiene Fonasa?", "Fonasa tiene cuatro tramos..."), ...]  # lista de pares
url, body = armar_peticion(...)            # una función que devuelve dos valores, en una tupla
for consulta, referencia in casos:         # desempaquetar cada par al recorrer
for accion, observacion in resultado["intermediate_steps"]:
listo, _, _ = select.select(...)           # "_" = "este valor no me interesa"
if respuesta.status_code in (401, 403):    # ¿está en esta tupla?
```

**Conjunto (`set`):** valores sin repetir y sin orden. Sirve para comparar grupos.

```python
comunes = set(tokens_ref) & set(tokens_resp)   # & = elementos en ambos (intersección)
set(expresion) <= permitido                    # <= = ¿todos están dentro de "permitido"?
```

**`Counter`:** un diccionario que cuenta cuántas veces aparece cada elemento.

```python
Counter(["el", "gato", "el"])                       # {'el': 2, 'gato': 1}
interseccion = conteo_referencia & conteo_respuesta # & = el mínimo de cada conteo
sum(interseccion.values())                          # total de coincidencias (en precision.py)
```

**Comprensiones:** una forma corta de construir una colección recorriendo otra.

```python
faltantes = [clave for clave in claves_requeridas if clave not in datos]  # lista filtrada
sum(r["f1"] for r in resultados) / n                                     # promedio
"\n".join(b["text"] for b in salida if isinstance(b, dict) and b.get("type") == "text")
```

Se leen así: "para cada `clave` en `claves_requeridas`, si no está en `datos`, quédate con `clave`".

### 10.8 Control de flujo

```python
if respuesta.status_code in (401, 403):        # if / elif / else: elegir según una condición
    raise ValueError("Credencial inválida...")
elif ...:
    ...
else:
    ...

grupo = "cinco F1 más bajos" if numero <= 5 else "cinco F1 más altos"   # if en una línea

for intento in range(1, intentos + 1):         # range(1, 4) → 1, 2, 3 (el final no se incluye)
    ...

for numero, caso in enumerate(muestra, start=1):   # enumerate da el número de vuelta y el elemento
    ...

while True:                                    # repetir "para siempre"...
    entrada = input("\nTu pregunta: ").strip()
    if entrada.lower() == "salir":
        break                                  # ...hasta un break, que sale del bucle
    if not entrada:
        continue                               # continue salta a la siguiente vuelta
    probar(entrada)
```

**Un `return` dentro de un bucle** termina la función de inmediato. Así funcionan:
- `consultar_tramite`: devuelve apenas encuentra la institución.
- `pedir_valoracion`: repite la pregunta hasta recibir una opción válida.

### 10.9 Funciones

```python
def con_reintento(funcion: Callable[..., Any], intentos: int = 3, espera_base: float = 2) -> Any:
    """Docstring: describe qué hace la función."""
    ...
    return funcion()
```

- **`def`** define la función. **`return`** devuelve un valor; sin `return`, la función devuelve `None`.
- **Parámetros con valor por defecto** (`intentos: int = 3`): si no los pasas, toman ese valor.
- **Argumentos con nombre** al llamar, que hacen el código más claro:
  `evaluar_modelo(nombre_modelo="...", pregunta=..., repeticiones=4)`.
- **Devolver varios valores:** `return url, body` devuelve una tupla.
- **Docstring:** el texto entre `"""` justo después del `def`. En una función normal es documentación. En una herramienta con `@tool`, **es lo que lee el modelo** para decidir si usarla.

**Anotaciones de tipo** (*type hints*): indican qué tipo se espera, pero Python **no las obliga**. Pydantic y LangChain sí las leen para validar y para describir las herramientas al modelo.

| Anotación | Significa | Dónde |
|---|---|---|
| `texto: str`, `-> str` | Recibe o devuelve texto | Casi todas las funciones nuevas |
| `list[str]` | Lista de textos | `tokenizar` |
| `dict[str, float]` | Diccionario de texto a decimal | `calcular_precision_cobertura_f1` |
| `-> None` | No devuelve nada | `registrar_aprobacion` (B23) |
| `Callable[..., Any]` | "Una función, con cualquier argumento" | `con_reintento` |
| `Any` | "Cualquier tipo" | `con_reintento` |

**Funciones como valores.** Una función se puede pasar como argumento, sin los paréntesis:

```python
con_reintento(siempre_falla)                         # se pasa la función, no su resultado
con_reintento(lambda: enviar_peticion(url, body))    # una lambda sin parámetros "envuelve" la llamada
```

Con la `lambda`, `con_reintento` decide cuándo llamar y puede repetir la llamada si falla.

**`lambda`:** una función de una sola expresión y sin nombre. Usos en el proyecto:

```python
sorted(resultados, key=lambda r: r["f1"])            # qué valor usar para ordenar
lambda resultado: {"situacion": resultado}           # pegamento entre pasos de una chain
lambda x: x["categoria"] == "queja"                  # condición de RunnableBranch
lambda texto: texto.strip().lower()                  # normalización
```

**`global`:** permite que una función modifique una variable definida fuera de ella (`costo_total_sesion` en `registrar_costo`). Se usa poco porque complica las pruebas: por eso `tests/test_cliente.py` la reinicia antes de cada prueba.

**Funciones dentro de funciones.** También se pueden definir funciones dentro de otra o dentro del `__main__`. Ejemplos: `mostrar_clasificacion` en `enrutamiento.py` y `siempre_falla` en una prueba.

### 10.10 Errores y excepciones

Cuando algo sale mal, Python **lanza una excepción**. Si nadie la atrapa, el programa se detiene y muestra un *traceback*. Se lee **de abajo hacia arriba**: la última línea dice el tipo de error y su mensaje.

```python
try:
    respuesta = requests.post(url, json=body, timeout=30)       # código que puede fallar
except requests.exceptions.ConnectionError:                     # atrapar un tipo específico
    raise RuntimeError("Error de conexión...")                  # convertirlo en otro más claro
except (KeyError, IndexError):                                  # atrapar varios tipos a la vez
    ...
except Exception as error:                                      # atrapar cualquiera y guardarlo en "error"
    logger.exception("Error procesando mensaje")
```

- **`raise X("mensaje")`** lanza un error tuyo, por ejemplo cuando la pregunta viene vacía en `armar_peticion`.
- **`raise` solo**, dentro de un `except`, vuelve a lanzar el mismo error. `con_reintento` lo usa en el último intento.
- **`except Exception`** atrapa casi todo. Úsalo solo como red de seguridad final y **siempre registrando** el error (Bloque 20).

| Excepción | Cuándo aparece en este proyecto |
|---|---|
| `ValueError` | Un valor no es válido: pregunta vacía, credencial 401/403, JSON con la estructura equivocada |
| `TypeError` | El tipo es incorrecto: `limpiar_texto(123)` |
| `KeyError` | Falta una clave en un diccionario: `x["categoria"]` sin categoría, o una variable faltante en una plantilla |
| `IndexError` | Falta una posición en una lista: `[0]` sobre una lista vacía |
| `TimeoutError` | El servicio no respondió o devolvió 429/5xx. Es el único error que `con_reintento` reintenta |
| `RuntimeError` | Error general convertido a un mensaje entendible (`consultar_modelo`, `enviar_peticion`) |
| `ConnectionError` | Fallo de red, simulado en las pruebas |
| `FileExistsError` / `FileNotFoundError` | El archivo ya existe o no existe (`revision_manual.py`, B23) |
| `json.JSONDecodeError` | El texto no es JSON válido |
| `pydantic.ValidationError` | Un argumento no cumple el `args_schema` (Bloque 22) |
| `ModuleNotFoundError` | Falta instalar un paquete, o el `import` apunta a una ruta que no existe |
| `IndentationError` | La indentación está mal, por ejemplo con tabulaciones y espacios mezclados |
| `EOFError` | `input()` sin una terminal conectada (Bloque 23) |

### 10.11 Clases y objetos

- **Clase:** un molde. **Objeto** o **instancia:** algo creado con ese molde.
  `modelo = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", api_key=API_KEY)` crea un objeto de la clase `ChatGoogleGenerativeAI`.
- **Atributos:** datos guardados en el objeto. Se leen con punto: `respuesta.content`, `accion.tool`, `respuesta.status_code`.
- **Métodos:** funciones del objeto. Se llaman con punto y paréntesis: `cadena.invoke({...})`, `respuesta.json()`, `latencias.append(x)`.
- **Métodos de clase:** se llaman sobre la clase, no sobre un objeto, y devuelven un objeto nuevo. Ejemplos: `PromptTemplate.from_template("...")`, `ChatPromptTemplate.from_messages([...])` y `RunnablePassthrough.assign(categoria=...)`.

**Herencia.** La única clase que define el proyecto es esta:

```python
class ArgumentosConsultaTramite(BaseModel):          # hereda de BaseModel (Pydantic)
    institucion: str = Field(description="...")      # cada atributo: nombre, tipo y reglas
    incluir_canal: bool = Field(default=False, description="...")
```

`(BaseModel)` significa que la clase hereda todo lo que sabe hacer `BaseModel`: validar tipos, convertirse en un esquema JSON, etc. Tú solo declaras los campos.

**Comprobar tipos:**
- `isinstance(salida, str)` responde si `salida` es un texto. Se usa en `extraer_texto`.
- `type(texto).__name__` da el nombre del tipo, como `"int"`. Se usa para el mensaje de `limpiar_texto`.

**Decoradores.** Una línea con `@` encima de una función la transforma:
- `@tool` convierte la función en una herramienta de LangChain. Después del decorador ya no es una función común: se usa con `.invoke({...})`.
- `@tool("consultar_tramite", args_schema=...)` hace lo mismo, con nombre y esquema explícitos.
- `@pytest.fixture(autouse=True)` convierte la función en una preparación que corre antes de cada prueba.

**Por qué funciona `|` entre piezas de LangChain.** Las clases pueden definir qué hace un operador. LangChain define `|` para sus piezas, igual que Python define `+` para unir textos o listas.

### 10.12 Archivos, JSON y rutas

```python
with open("docs/resultados_metricas.json", "w", encoding="utf-8") as archivo:
    json.dump(resultados, archivo, indent=2, ensure_ascii=False)
```

- **`with ... as archivo:`** abre el archivo y lo **cierra solo** al terminar el bloque, incluso si hay un error.
- **Modos de apertura:**
  - `"r"`: leer.
  - `"w"`: escribir; borra el contenido anterior.
  - `"a"`: agregar al final. Lo usa el log y el `trazas_agente.jsonl` del B23.
- **`encoding`:**
  - `encoding="utf-8"` evita que las tildes y la "ñ" se corrompan.
  - `"utf-8-sig"` además tolera la marca BOM que agregan algunos editores en Windows.

**JSON** es texto con forma de diccionarios y listas. El módulo `json` lo convierte:

| Función | De → a |
|---|---|
| `json.dump(objeto, archivo)` | Objeto de Python → archivo JSON |
| `json.load(archivo)` | Archivo JSON → objeto de Python |
| `json.dumps(objeto)` | Objeto de Python → texto JSON |
| `json.loads(texto)` | Texto JSON → objeto de Python (`parsear_respuesta_json`) |

Opciones:
- `indent=2` deja el archivo legible, con sangría.
- `ensure_ascii=False` guarda las tildes tal cual, en vez de códigos como `ñ`.

**`pathlib.Path`:** rutas de archivo como objetos (`revision_manual.py`).

```python
raiz = Path(__file__).resolve().parents[1]     # __file__ = este archivo; parents[1] = la carpeta del proyecto
ruta = raiz / "docs" / "revision_manual.json"  # "/" une partes de la ruta
ruta.exists()                                  # ¿existe?
ruta.open("r", encoding="utf-8-sig")           # abrir
```

### 10.13 Biblioteca estándar usada

Vienen con Python y no hay que instalarlas.

| Módulo | Qué se usa | Para qué | Dónde |
|---|---|---|---|
| `os` | `os.getenv("API_KEY")` | Leer una variable de entorno (devuelve `None` si no existe) | Casi todos los archivos de `src/` |
| `time` | `time.sleep(s)`, `time.perf_counter()` | Esperar; medir la latencia (restando dos mediciones) | `cliente.py`, `consistencia.py`, `evaluacion_modelos.py` |
| `random` | `random.uniform(a, b)` | Un decimal al azar: el *jitter* del reintento | `cliente.py` |
| `json` | `dump`, `load`, `dumps`, `loads` | Leer y escribir JSON | Varios |
| `re` | `re.sub(patrón, reemplazo, texto)` | Buscar y reemplazar con expresiones regulares | `pipeline_limpieza.py`, `consumir_gemini.py` |
| `collections` | `Counter` | Contar elementos | `pipeline_limpieza.py`, `precision.py` |
| `pathlib` | `Path` | Rutas de archivo | `revision_manual.py` |
| `typing` | `Callable`, `Any` | Anotaciones de tipo | `cliente.py` |
| `logging` | `basicConfig`, `getLogger`, `warning`, `exception` | Registrar eventos con nivel de severidad | `enrutamiento.py` |
| `unittest.mock` | `Mock`, `MagicMock`, `patch` | Objetos falsos para las pruebas (§10.16) | `tests/` |
| `datetime` | `datetime.now(timezone.utc).isoformat()` | Fecha y hora, como texto estándar | Bloque 23 (aún no en el repo) |
| `select`, `sys` | `select.select([sys.stdin], ...)`, `sys.stdin.readline()` | Esperar lo que se escribe en la terminal, con límite de tiempo | Bloque 23 (aún no en el repo) |

**Expresiones regulares (`re`)**, explicadas con los patrones del proyecto:

````python
re.sub(r"[^\w\s]", "", texto)          # [^ ] = "cualquier carácter que NO sea"; \w = letra, número o _; \s = espacio
                                       # → borra la puntuación
re.sub(r"\s+", " ", texto)             # \s+ = uno o más espacios seguidos → los deja en uno
re.sub(r"^```(?:json)?\s*", "", t)     # ^ = al inicio; (?:json)? = "json" opcional
                                       # → quita la marca ```json que a veces agrega el modelo
re.sub(r"\s*```$", "", t)              # $ = al final → quita el ``` de cierre
````

**`logging`, en detalle:**

```python
logging.basicConfig(level=logging.WARNING, filename="errores.log", encoding="utf-8",
                    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s", force=True)
logger = logging.getLogger(__name__)    # un registrador con el nombre del módulo
logger.warning("La ruta falló. Error: %s", error)   # %s se reemplaza por el valor
logger.exception("Error procesando mensaje")         # dentro de un except: agrega el traceback
```

- **Niveles, de menor a mayor:** `DEBUG < INFO < WARNING < ERROR < CRITICAL`. Con `level=logging.WARNING` se guardan los avisos y errores, pero no los mensajes informativos.
- **`force=True`** reemplaza cualquier configuración de logging anterior.

**Funciones incluidas (*built-ins*), sin `import`:**

| Función | Qué hace |
|---|---|
| `print()` | Muestra en la consola |
| `input()` | Pide un texto por la terminal |
| `len()` | Largo de una lista, un texto o un diccionario |
| `sum()` | Suma |
| `min()` | El menor de varios valores |
| `sorted()` | Devuelve una copia ordenada |
| `range()` | Secuencia de números |
| `enumerate()` | Numera los elementos al recorrerlos |
| `isinstance()` / `type()` | Revisan tipos |
| `str()` / `set()` | Convierten a texto o a conjunto |
| `iter()` / `next()` | Recorren una secuencia de a un elemento: en `test_cadena_tres_pasos.py`, cada llamada al modelo falso toma la siguiente respuesta con `next(respuestas)` |
| `eval()` | Ejecuta un texto como código Python |

> **Peligro de `eval()`.** Ejecuta cualquier código que reciba. Por eso la herramienta `calcular` del curso primero revisa que el texto solo tenga números y operadores. Nunca pases texto de un usuario a `eval` sin filtrarlo.

### 10.14 Dependencias externas (`requirements.txt`)

El nombre para instalar no siempre coincide con el del `import`: los guiones pasan a guion bajo.

| Paquete (`pip install`) | Se importa como | Qué aporta | Dónde |
|---|---|---|---|
| `requests` | `requests` | Hacer peticiones HTTP a la API de Gemini | `consumir_gemini.py` |
| `python-dotenv` | `dotenv` | `load_dotenv()` carga el `.env` en las variables de entorno | Casi todos los archivos de `src/` |
| `pytest` | `pytest` | Descubrir y correr pruebas | `tests/` |
| `langchain-core` | `langchain_core` | Las piezas de LangChain: plantillas, parsers, runnables, herramientas, memoria | Bloques 18–22 |
| `langchain-google-genai` | `langchain_google_genai` | `ChatGoogleGenerativeAI`, el modelo Gemini dentro de LangChain | Bloques 18–22 |
| `langchain-classic` | `langchain_classic` | `AgentExecutor` y `create_tool_calling_agent` | Bloques 21–22. **Falta en `requirements.txt`** |
| `pydantic` | `pydantic` | `BaseModel`, `Field` y `ValidationError` | Bloque 22 |
| `langchain` | `langchain` | Paquete general de LangChain; el código no lo importa directamente | — |
| `langgraph` | `langgraph` | Instalado, pero aún sin usar. Es el reemplazo que recomienda LangChain para la memoria | — |

**Cómo usa el proyecto cada una:**

- **`requests`:**
  - `requests.post(url, json=body, timeout=30)` envía el diccionario `body` como JSON y espera hasta 30 segundos.
  - La respuesta trae `.status_code` (200 = bien, 401/403 = credencial, 429 = límite, 5xx = error del proveedor), `.headers.get("Retry-After")` y `.json()`, que convierte la respuesta en un diccionario.
  - Errores: `requests.exceptions.ConnectionError`, `Timeout` y `JSONDecodeError`.
- **`python-dotenv`:** `load_dotenv()` lee el archivo `.env` y deja `API_KEY` disponible para `os.getenv("API_KEY")`. Debe correr **antes** de crear el modelo.
- **`pytest`:**
  - Encuentra solo los archivos `test_*.py` y las funciones `test_*`.
  - `assert condición` falla la prueba si la condición es falsa.
  - `with pytest.raises(ValueError):` verifica que se lance ese error.
  - Las *fixtures* (`@pytest.fixture`) preparan el terreno. `caplog` es una fixture ya incluida, que captura lo que se registró con `logging`.
- **`pydantic`:** valida datos según los tipos declarados en una clase.
  - `Field(description=...)` describe el campo (el modelo lo lee).
  - `Field(default=False)` le da un valor por defecto.
  - `Field(gt=0)` exige un valor mayor que 0.

**Dependencias transitivas.** El resto de `requirements.txt` son librerías que **tus** dependencias necesitan, así que llegan solas: `httpx`, `google-genai`, `langsmith`, `tenacity`, `orjson`, etc. No las usas directamente.

> `dotenv==0.9.9` es un paquete distinto de `python-dotenv` y sobra: el que se usa es `python-dotenv`.

### 10.15 LangChain para principiantes

**Runnable** es la idea central: cualquier pieza que tenga el método `.invoke(entrada)`.
- `pieza1 | pieza2` crea una pieza nueva que pasa la salida de la primera a la segunda.
- Si pones una función común en medio de un `|`, LangChain la envuelve sola en un `RunnableLambda`.

Lo que viaja entre piezas casi siempre es un **diccionario cuyas claves coinciden con los `{huecos}`** de la plantilla siguiente.

| Clase o función | Recibe → devuelve | Para qué | Bloque |
|---|---|---|---|
| `PromptTemplate.from_template("...{x}...")` | `{"x": ...}` → prompt | Plantilla de texto con huecos | 18 |
| `ChatPromptTemplate.from_messages([...])` | dict → lista de mensajes | Plantilla con roles: `"system"` (instrucciones) y `"human"` (usuario) | 21 |
| `MessagesPlaceholder("nombre")` | — | Un espacio en el prompt donde se insertan varios mensajes: `agent_scratchpad`, `chat_history` | 21–22 |
| `ChatGoogleGenerativeAI(...)` | prompt → `AIMessage` | El modelo Gemini | 18 |
| `AIMessage` | — | Mensaje del modelo; el texto está en `.content` | 18 |
| `StrOutputParser()` | `AIMessage` → `str` | Extraer el texto | 18 |
| `RunnableLambda(f)` | lo que reciba `f` → lo que devuelva | Usar una función como pieza | 18 |
| `RunnablePassthrough()` | x → x | Dejar pasar la entrada sin cambios | 19 |
| `RunnablePassthrough.assign(k=pieza)` | dict → el mismo dict + `k` | Agregar una clave sin perder las demás | 19 |
| `RunnableBranch((cond, ruta), ..., por_defecto)` | dict → resultado de la ruta elegida | Bifurcar | 19 |
| `.with_fallbacks([alternativas], exception_key="error")` | igual que la pieza original | Alternativas si la pieza falla | 20 |
| `@tool` | función → herramienta | Darle al agente una acción | 21 |
| `create_tool_calling_agent(llm, tools, prompt)` | — | Arma el agente que decide | 21 |
| `AgentExecutor(agent, tools, ...)` | `{"entrada": ...}` → `{"output", "intermediate_steps", ...}` | Ejecuta el ciclo razonar-actuar-observar | 21 |
| `InMemoryChatMessageHistory()` | — | Lista de mensajes de una sesión, en memoria | 22 |
| `RunnableWithMessageHistory(...)` | igual + `config` con `session_id` | Agrega memoria por sesión | 22 |

**Parámetros de `ChatGoogleGenerativeAI` usados en el proyecto:**

| Parámetro | Qué controla |
|---|---|
| `model` | El modelo de Gemini que se usa |
| `api_key` | La clave de la API |
| `temperature` | 0 = respuestas estables; cerca de 1 = más variadas |
| `timeout` | Segundos máximos de espera |
| `max_retries` | Cuántos reintentos automáticos hace |

**Parámetros de `AgentExecutor` usados en el proyecto:**

| Parámetro | Qué hace |
|---|---|
| `verbose=True` | Imprime la traza mientras ocurre |
| `return_intermediate_steps=True` | Devuelve la traza en el resultado, para verificarla desde el código |
| `max_iterations` | Corta el ciclo después de N vueltas (por defecto, 15) |

### 10.16 Pruebas con objetos falsos (*mocks*)

Una prueba no debería llamar a la API real: sería lenta, costaría cuota y daría resultados distintos cada vez. En su lugar se usan **objetos falsos** que se comportan como tú les indicas.

```python
from unittest.mock import Mock, MagicMock, patch

respuesta_falsa = Mock(status_code=401)                  # un objeto con el atributo que necesitas
respuesta_falsa.json.return_value = {"texto": "..."}     # qué devuelve respuesta_falsa.json()

clasificacion_falsa = MagicMock()
clasificacion_falsa.return_value = "queja"               # qué devuelve al llamarlo
clasificacion_falsa.side_effect = ConnectionError("simulado")   # en vez de devolver, LANZA este error
modelo_falso.side_effect = [AIMessage(...), AIMessage(...)]     # una respuesta distinta en cada llamada

assert cadena_queja_falsa.called          # ¿se llamó al menos una vez?
funcion.assert_called_once()              # ¿se llamó exactamente una vez?
mock_sleep.assert_not_called()            # ¿nunca se llamó?
modelo_falso.call_count == 3              # ¿cuántas veces se llamó?
```

**`patch`** reemplaza algo **mientras dura el bloque `with`**, y después lo restaura:

```python
with patch("src.consumir_gemini.requests.post", return_value=respuesta_falsa):
    with pytest.raises(ValueError):
        enviar_peticion("https://ejemplo.invalid", {"pregunta": "test"})
```

La ruta del `patch` es **donde se usa** lo que reemplazas (`src.consumir_gemini.requests.post`), no donde se definió.

**Tres reglas para hacer mocks dentro de LangChain**, aprendidas en los Bloques 18 a 20:
1. **Configura `.return_value` o `.side_effect` en el mock mismo**, no en `.invoke`: dentro de una chain, LangChain llama al mock como una función.
2. **Si el mock reemplaza al modelo, devuelve un `AIMessage` real**, porque `StrOutputParser` necesita un mensaje genuino.
3. **Para forzar un fallo que active un fallback, usa un `RunnableLambda` real que lance la excepción.**

**Fixtures:**

```python
@pytest.fixture(autouse=True)            # autouse: corre antes de CADA prueba del archivo
def reiniciar_costo_total():
    cliente.costo_total_sesion = 0       # preparar
    yield                                # aquí corre la prueba

def test_procesar_mensaje_seguro_no_propaga_excepciones(caplog):   # caplog: fixture incluida
    with caplog.at_level(logging.ERROR, logger="src.enrutamiento"):
        resultado = procesar_mensaje_seguro(cadena_falsa, "mensaje de prueba")
    assert "Error procesando mensaje" in caplog.text
```

**Estructura de una prueba (preparar, ejecutar, verificar):** primero arma los objetos falsos, después llama a la función y al final usa `assert` sobre el resultado. Varias pruebas cortas valen más que una larga: si una falla, sabes exactamente qué se rompió.

### 10.17 Patrones de diseño que usa el proyecto

| Patrón | Qué es | Dónde |
|---|---|---|
| **Recibir las piezas como parámetros** (inyección de dependencias) | La función recibe el modelo o la ruta en vez de crearlos adentro, así la prueba puede pasar uno falso | `construir_cadena(modelo)`, `construir_cadena_con_enrutamiento(...)` |
| **Construir aparte de ejecutar** | `construir_*` arma la chain y la devuelve sin invocarla | Bloques 18–20 |
| **Guardia `__main__`** | Lo que llama a la API va dentro de `if __name__ == "__main__":` | Archivos de los Bloques 18–22 |
| **Validar en la entrada** | Rechazar datos inválidos antes de usarlos | `armar_peticion` (pregunta vacía), `limpiar_texto` (`TypeError`), filtro de `calcular`, Pydantic |
| **Normalizar antes de comparar** | `.strip().lower()` o `.casefold()` antes del `==` | Clasificación, `consultar_tramite` |
| **Traducir errores técnicos** | Convertir un error de `requests` en un mensaje entendible | `enviar_peticion`, `consultar_modelo` |
| **Reintento con espera exponencial y *jitter*** | Reintentar solo los errores pasajeros, esperando cada vez más (2 s, 4 s, 8 s…, con tope) más un poco de azar para no reintentar todos a la vez | `con_reintento` |
| **Respaldo, red de seguridad y registro** | `with_fallbacks` en las rutas, `try/except` general y `logging` | `enrutamiento.py` |
| **Herramientas que devuelven texto en vez de lanzar errores** | El agente puede seguir razonando con el error | Herramientas de los agentes |
| **Datos separados de la lógica** | Los textos y configuraciones van en diccionarios aparte | `BANCO_DE_PROMPTS`, `TRAMITES`, `casos` |
| **Guardar el avance de a poco** | Escribir después de cada paso y no sobrescribir trabajo anterior | `revision_manual.py` (guarda tras cada caso; `FileExistsError` si ya existe) |

### 10.18 Mapa de archivos

| Archivo | Etapa del curso | Qué hace | Python destacado |
|---|---|---|---|
| `src/consumir_gemini.py` | Módulo 1 | Arma y envía la petición REST a Gemini, extrae el texto, calcula el costo y parsea JSON | `requests`, diccionarios anidados, excepciones, `re`, `json` |
| `src/prompts/banco.py` | Módulo 1 | Tres prompts con `response_schema` (respuesta en JSON) | Lista de diccionarios |
| `src/consistencia.py` | Módulo 1 | Prueba cada prompt 3 veces y guarda cuántas respuestas fueron válidas | `for` anidado, `json.dump` |
| `src/evaluacion_modelos.py` | Módulo 1 | Compara la latencia y el costo de 3 modelos | `time.perf_counter`, argumentos con nombre |
| `src/cliente.py` | Módulo 2 (B12–B14) | `consultar_modelo` con reintento y registro de costo | Funciones como parámetros, `lambda`, `global` |
| `src/pipeline_limpieza.py` | Bloque 15 | Limpiar, tokenizar y contar palabras | `re`, `Counter`, anotaciones de tipo |
| `src/pipeline_texto.py` | Bloque 15 | Coincidencia de palabras con texto crudo vs. procesado | Conjuntos y `&` |
| `src/precision.py` | Bloques 16–17 | Precisión, cobertura y F1 de 20 casos de Fonasa y RSH | `Counter &`, `**metricas`, `sorted` |
| `src/revision_manual.py` | Bloque 17 | Revisión manual de 10 casos por consola | `input`, `while True`, `Path`, `FileExistsError` |
| `src/cadena_tres_pasos.py` | Bloque 18 | Chain extraer → redactar → revisar | `lambda`, `\|` |
| `src/enrutamiento.py` | Bloques 19–20 | Clasificación, tres rutas, fallback y red de seguridad | `RunnableBranch`, `logging`, `try/except` |
| `src/agente_con_herramientas.py` | Bloque 21 | Agente con dos herramientas y bucle interactivo | `@tool`, `AgentExecutor`, `while True` |
| `src/agente_con_memoria.py` | Bloque 22 | Agente con `args_schema` y memoria por sesión | Clase `BaseModel`, `RunnableWithMessageHistory` |
| `src/bifurcacion.py`, `src/*_course.py` | Bloques 19, 21, 22 | Código de referencia de la clase (sin commit) | — |
| `tests/test_pipeline.py` | Bloque 15 | 2 pruebas de `procesar_texto` | `assert` |
| `tests/test_cliente.py` | Bloque 14 | 7 pruebas de `enviar_peticion`, `con_reintento`, `registrar_costo` y `consultar_modelo` | `patch`, `pytest.raises`, fixture |
| `tests/test_cadena_tres_pasos.py` | Bloque 18 | 1 prueba de la chain con un modelo falso | `RunnableLambda`, `iter`/`next` |
| `tests/test_enrutamiento.py` | Bloque 19 | 5 pruebas de rutas y normalización | `MagicMock`, `AIMessage` |
| `tests/test_orquestacion.py` | Bloque 20 | 4 pruebas de fallback y red de seguridad | `side_effect`, `caplog` |

### 10.19 Glosario

| Término | Significado |
|---|---|
| **LLM** | Modelo de lenguaje grande, como Gemini |
| **Prompt** | El texto que se le envía al modelo |
| **System instruction / mensaje `system`** | Instrucciones generales que el modelo sigue en toda la conversación |
| **Token** | Pedazo de texto (aprox. una palabra o parte de ella). Las APIs cobran por token |
| **API / endpoint** | Servicio al que se le hacen peticiones por internet; el endpoint es su URL |
| **API key** | Clave secreta que identifica tu cuenta ante la API |
| **JSON** | Formato de texto para datos con forma de diccionarios y listas |
| **Chain** | Secuencia fija de pasos conectados con `\|` |
| **Runnable** | Cualquier pieza de LangChain con `.invoke()` |
| **Agente** | Programa en que el modelo decide qué herramienta usar |
| **Herramienta (*tool*)** | Función que el agente puede llamar |
| **Traza** | Registro de qué herramientas usó el agente, con qué argumentos y qué obtuvo |
| **Sesión** | Una conversación, identificada por su `session_id` |
| **Fallback** | Alternativa que se usa cuando un paso falla |
| **Backoff / jitter** | Esperar cada vez más entre reintentos / agregar un poco de azar a esa espera |
| **Mock** | Objeto falso que reemplaza a uno real en una prueba |
| **Fixture** | Preparación automática que `pytest` corre antes de una prueba |
| **Traceback** | El detalle de un error, con la cadena de llamadas que lo provocó |
| **Entorno virtual** | Carpeta con un Python y librerías propios del proyecto |
| **Dependencia transitiva** | Librería que no instalas tú, sino que llega porque otra la necesita |
| **Deprecación** | Aviso de que algo se eliminará en una versión futura; todavía funciona |
| **Variable de entorno** | Valor configurado fuera del código, como `API_KEY`, que se lee con `os.getenv` |
