# Bloque 21: primer agente con herramientas y traza de decisión

Clase del 5 de noviembre de 2026. Esta guía explica el Bloque 21 del curso. El bloque abre la Unidad 2.4 del Módulo 2 y tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Chain vs. agente: razonamiento, acción y herramientas | [15701](https://learning-pro.skillnest.com/mod/page/view.php?id=15701) |
| 2 | Agente en vivo con dos herramientas y su traza de decisión | [15702](https://learning-pro.skillnest.com/mod/page/view.php?id=15702) |
| 3 | Implementa tu agente con al menos dos herramientas **[Práctica]** | [15703](https://learning-pro.skillnest.com/mod/page/view.php?id=15703) |

La guía termina con una sección sobre cómo aplicar esto a este repositorio.

---

## 1. El panorama general

Hasta el Bloque 20, **tú** decidías el camino. Aunque el flujo estuviera bifurcado con `RunnableBranch`, solo podía elegir entre las rutas que tú programaste. Además, cada entrada pasaba por exactamente una ruta: nunca por dos, nunca por ninguna y nunca dos veces por la misma.

Un **agente** invierte esa relación: el modelo decide en tiempo de ejecución qué acción tomar, y tú solo le das las herramientas.

| | Chain (B18–B20) | Agente (B21) |
|---|---|---|
| Quién define el camino | Tú, al encadenar los pasos | El modelo, entre las herramientas que le diste |
| Número de pasos | Fijo y predecible | Variable: depende de la entrada |
| Llamadas al modelo | Conocidas de antemano, así que el costo se calcula con `registrar_costo` | Un rango: al menos 2 con una herramienta y al menos 3 con dos |
| Fuentes de error | Tus errores de diseño | Tus errores de diseño, más que el modelo elija mal una herramienta o interprete mal su resultado |

El modelo sigue siendo el mismo (Gemini). Lo que cambia es lo que le pides: en una chain le pides **una respuesta**; en un agente le pides **que decida una acción**, en un formato que tu código pueda ejecutar.

---

## 2. Lección 1: chain vs. agente

### El patrón ReAct: razonar, actuar, observar

```
 ┌──► Razonamiento: ¿qué necesito hacer?
 │        │
 │        ▼
 │    Acción: herramienta + argumentos   ──►  tu código la ejecuta
 │                                                   │
 └─── Observación: el resultado  ◄───────────────────┘
          (se repite hasta tener lo necesario para responder)
```

Traza simplificada:

```
# "¿cuánto es 340 más 215?"
# Pensamiento: necesito una suma, uso la herramienta de cálculo.
# Acción: calcular(expresion="340 + 215")
# Observación: 555
# Pensamiento: ya tengo el resultado.
# Respuesta final: 340 más 215 es 555.
```

Esta traza no es una simplificación pedagógica: es lo que imprime un agente real con `verbose=True`.

### Qué es una herramienta

Una herramienta es una **función común de Python** con un nombre y una descripción. El modelo lee la descripción para decidir cuándo usarla. El decorador `@tool` convierte la función en un `Runnable`:

```python
from langchain_core.tools import tool

@tool
def buscar_en_documentacion(consulta: str) -> str:
    """Busca información relevante en la documentación interna del producto."""
    articulos = {
        "instalación": "Para instalar, corre 'pip install' seguido del nombre del paquete.",
        "facturación": "La facturación se gestiona desde el panel de Configuración.",
    }
    for clave, texto in articulos.items():
        if clave in consulta.lower():
            return texto
    return "No encontré información para esa consulta."

print(buscar_en_documentacion.invoke("¿cómo hago la instalación?"))
# Para instalar, corre 'pip install' seguido del nombre del paquete.
```

- **El docstring es la descripción que lee el modelo**, no un comentario decorativo. Si es vago ("hace cosas"), el agente elige mal.
- **Las anotaciones de tipo** (`consulta: str`) pasan al esquema que recibe el modelo. Sin ellas, la herramienta se crea igual, pero el modelo tiene más probabilidad de pasarle argumentos con el formato equivocado.

| Error | Cuándo aparece |
|---|---|
| `ValueError: Function must have a docstring if description not provided` | Al **definir** la función con `@tool` y sin docstring, no al invocarla. |
| Sin anotaciones de tipo | No hay error, pero el esquema que recibe el modelo pierde información. |

### Cuándo **no** conviene un agente

- **El camino es siempre el mismo.** Una chain es más rápida, más barata y más fácil de probar.
- **Necesitas una respuesta en un tiempo acotado.** Cada vuelta del ciclo es una llamada más, y no sabes cuántas vueltas habrá.
- **Hay pocos caminos y los conoces de antemano.** Un `RunnableBranch` con 2 o 3 condiciones tiene menos superficie de fallo.

Un agente conviene cuando el camino depende de la entrada de formas que **no podrías enumerar por completo de antemano**.

### Autochequeo

1. **Un chatbot que siempre responde con la misma política de devoluciones** usa una chain, porque el camino no depende de la entrada.
2. **Un asistente que a veces busca en la documentación, a veces consulta un pedido y a veces no usa nada** usa un agente, porque no se pueden enumerar todas las combinaciones.

---

## 3. Lección 2: agente en vivo con dos herramientas

### Dependencias

```bash
pip install langchain langchain-core langchain-google-genai langchain-classic python-dotenv
```

Desde LangChain 1.x, `AgentExecutor` y `create_tool_calling_agent` ya no están en `langchain`: viven en el paquete aparte **`langchain-classic`**. Si importas desde `langchain.agents`, el import falla.

### Dos herramientas con propósitos distintos

```python
@tool
def buscar_en_documentacion(consulta: str) -> str:
    """Busca información relevante en la documentación interna del producto.

    Usar cuando la pregunta es sobre cómo funciona algo del sistema."""
    documentacion = {
        "reintentos": "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente.",
        "costos": "El costo se calcula a partir de totalTokenCount, según la tarifa vigente.",
    }
    for clave, texto in documentacion.items():
        if clave in consulta.lower():
            return texto
    return "No se encontró información sobre esa consulta en la documentación."


@tool
def calcular(expresion: str) -> str:
    """Evalúa una expresión aritmética simple, como '340 + 215'.
    Usar cuando la pregunta requiere un cálculo numérico."""
    permitido = set("0123456789+-*/(). ")
    if not set(expresion) <= permitido:
        return "Expresión no permitida."
    try:
        return str(eval(expresion))
    except Exception as e:
        return f"Error al evaluar la expresión: {e}"
```

Fíjate en el docstring: dice **qué hace** y **cuándo usarla** ("Usar cuando…"). `calcular` filtra los caracteres antes de llamar a `eval()`. Es la misma idea de validar la entrada que viste en el Bloque 7.

### Armar el agente

```python
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

herramientas = [buscar_en_documentacion, calcular]

prompt_agente = ChatPromptTemplate.from_messages([
    ("system", "Eres un asistente que responde preguntas usando las herramientas disponibles cuando las necesites."),
    ("human", "{entrada}"),
    MessagesPlaceholder("agent_scratchpad"),
])

agente = create_tool_calling_agent(modelo, herramientas, prompt_agente)
ejecutor_agente = AgentExecutor(agent=agente, tools=herramientas, verbose=True)
```

| Pieza | Para qué sirve |
|---|---|
| `create_tool_calling_agent(modelo, herramientas, prompt)` | Arma el agente que **decide** la acción. |
| `AgentExecutor(...)` | Ejecuta el ciclo: llama a la herramienta, devuelve la observación y repite. |
| `MessagesPlaceholder("agent_scratchpad")` | Es donde LangChain anota qué herramientas se llamaron y qué devolvieron. Sin este espacio, el modelo no recuerda sus propias acciones dentro de la consulta. |
| `verbose=True` | Imprime la traza a medida que ocurre. |

### Las cuatro trazas de la lección

**1. Una sola herramienta (cálculo).**
```
> Entering new AgentExecutor chain...
Invoking: `calcular` with `{'expresion': '340 + 215'}`
555
340 más 215 es 555.
> Finished chain.
```

**2. La otra herramienta, con el mismo código.** Para "¿Cuántas veces reintenta el cliente ante un error?", el agente llama a `buscar_en_documentacion` con `{'consulta': 'reintentos'}`. Después **redacta su propia respuesta** a partir de la observación, en vez de copiarla.

**3. Dos herramientas encadenadas.** Para "¿Cuántas veces reintenta el cliente, y cuánto sería eso multiplicado por 2?":
```
Invoking: `buscar_en_documentacion` with `{'consulta': 'reintentos'}`
El cliente reintenta hasta 3 veces ...
Invoking: `calcular` with `{'expresion': '3 * 2'}`
6
El cliente reintenta hasta 3 veces, así que multiplicado por 2 es 6.
```
El agente arma el argumento de `calcular` **con el resultado de la primera herramienta**. Un `RunnableBranch` no puede hacer esto, porque una ruta no puede decidir consultar otra rama.

**4. Ninguna herramienta.** Para "¿Qué es LangChain?", el agente responde directamente y `intermediate_steps` queda como `[]`. Esto indica un buen diseño. Si el agente usa herramientas para preguntas que no las necesitan, la descripción de la herramienta es demasiado amplia.

### Leer la traza desde el código

`verbose=True` sirve para mirar la traza mientras desarrollas. Para **verificarla** en el código hay que activar `return_intermediate_steps`:

```python
ejecutor_agente = AgentExecutor(
    agent=agente, tools=herramientas, verbose=True, return_intermediate_steps=True,
)

resultado = ejecutor_agente.invoke({"entrada": "¿Cuánto es 340 más 215?"})
for accion, observacion in resultado["intermediate_steps"]:
    print(accion.tool, accion.tool_input, "->", observacion)
# calcular {'expresion': '340 + 215'} -> 555
```

Cada elemento es un par **(acción, observación)**:
- `accion.tool` es el nombre de la herramienta.
- `accion.tool_input` son sus argumentos.

### Problemas comunes

| Síntoma | Causa | Solución |
|---|---|---|
| `ModuleNotFoundError: No module named 'langchain_classic'` | Falta el paquete | `pip install langchain-classic` |
| Error de validación al crear `modelo` | Falta la clave en `.env` | Revisar `.env` y llamar a `load_dotenv()` antes de crear el modelo |
| 401 o 403 al invocar | La clave es inválida o venció | Revisar la clave |
| `NotImplementedError` en `create_tool_calling_agent` | El modelo no soporta *tool calling* | Usar un Gemini reciente con `ChatGoogleGenerativeAI` |
| `calcular("10 / 0")` | La herramienta lanzaría una excepción | Ya está cubierto por el `try/except` interno: el agente recibe el error como texto en la observación |

---

## 4. Lección 3: la actividad [Práctica]

### Qué se pide

Un agente **propio**, con herramientas **de tu dominio** (no las del ejemplo). Se entrega en `agente_con_herramientas.py`.

| Paso | Qué hacer |
|---|---|
| 1. Entorno y herramientas | Al menos **dos** herramientas con `@tool`. Cada docstring debe decir **cuándo** usarla, no solo qué hace. |
| 2. Agente | Usar `create_tool_calling_agent` y `AgentExecutor` con `return_intermediate_steps=True`. |
| 3. Validación | Al menos **dos pruebas manuales** (invocaciones reales), una por herramienta, confirmando la elección en `intermediate_steps`. |

### Ejemplo de otro dominio: envíos

```python
@tool
def consultar_estado_envio(numero_seguimiento: str) -> str:
    """Consulta el estado actual de un envío a partir de su número de seguimiento.
    Usar cuando el usuario pregunta dónde está su pedido."""
    estados = {"AR12345": "en tránsito, llega en 2 días", "AR67890": "entregado"}
    try:
        return estados[numero_seguimiento]
    except KeyError:
        return f"No se encontró un envío con el número {numero_seguimiento}."


@tool
def calcular_costo_envio(peso_kg: float, distancia_km: float) -> str:
    """Calcula el costo estimado de un envío según su peso y la distancia.
    Usar cuando el usuario pregunta cuánto va a costar enviar algo."""
    costo = 500 + (peso_kg * 120) + (distancia_km * 3)
    return f"El costo estimado es de ${costo:.2f}."
```

Dos reglas salen de este ejemplo:
- **Siempre devolver `str`.** El agente razona sobre texto. Si una herramienta devuelve un `dict`, aparece después un `'dict' object has no attribute 'lower'` al revisar la traza.
- **Los errores se capturan dentro de la herramienta.** Una excepción sin capturar interrumpe el ciclo del agente. Si la herramienta devuelve un texto descriptivo, el agente puede seguir razonando, por ejemplo para pedir que el usuario revise el número. Esto es distinto del `try/except` del Bloque 20: aquel envolvía toda la chain, y este vive dentro de cada herramienta.

### Verificar la elección (sin mirar la consola)

```python
resultado = ejecutor_agente.invoke({"entrada": "¿Dónde está mi pedido AR12345?"})
assert resultado["intermediate_steps"][0][0].tool == "consultar_estado_envio"
print(resultado["output"])
# Tu pedido AR12345 está en tránsito, llega en 2 días.
```

Que la respuesta final suene bien **no prueba** que el agente eligió bien: puede acertar por casualidad. Lo que da certeza sobre el camino que tomó es `intermediate_steps`.

### Verificar que **no** use herramientas cuando no corresponde

```python
def test_agente_no_usa_herramienta_para_pregunta_general():
    resultado = ejecutor_agente.invoke({"entrada": "¿Cómo puedo contactar a soporte?"})
    assert resultado["intermediate_steps"] == []
```

Si esta prueba falla, el problema no está en el test: la descripción de alguna herramienta es demasiado amplia.

### Errores frecuentes

- **Un docstring que describe la implementación** ("Busca en un diccionario y devuelve un string"). Escríbelo pensando en **qué pregunta del usuario** debería disparar la herramienta.
- **Dos herramientas demasiado parecidas.** El agente elige de forma inconsistente entre ellas.
- **Confiar en la respuesta final sin revisar `intermediate_steps`.**
- **`Agent stopped due to max iterations.`** Por defecto, `AgentExecutor` corta a las 15 iteraciones (`max_iterations=15`). Las causas habituales son observaciones ambiguas o dos herramientas compitiendo por la misma pregunta.

### Entrega

```bash
git add agente_con_herramientas.py
git commit -m "implementa agente con dos herramientas propias y su verificación"
git push
```

---

## 5. Inconsistencias del material

- **El modelo cambia entre páginas.** La lección 2 usa `gemini-3.8-flash` y la base de la actividad usa `gemini-2.0-flash`. En este proyecto el modelo es `gemini-3.1-flash-lite` (o el que ya uses en `src/`), con `api_key` explícita.
- **El material nombra `GEMINI_API_KEY` o `GOOGLE_API_KEY`.** En este repo la variable es `API_KEY` y se pasa como `ChatGoogleGenerativeAI(..., api_key=os.getenv("API_KEY"))`. Si no la pasas así, aparece el error "API key required" aunque `.env` esté bien.
- **El error del import viejo no coincide entre páginas.** La lección 2 dice que importar desde `langchain.agents` da `ModuleNotFoundError`; la actividad dice `ImportError`. Las dos versiones son equivalentes (`ModuleNotFoundError` es una subclase de `ImportError`).
- **La actividad pide pruebas "manuales, no automatizadas todavía"**, pero muestra `test_agente_no_usa_herramienta_para_pregunta_general` con la forma de una prueba de pytest. Esa prueba llama al modelo real, así que no corre sin clave ni red. Las pruebas con mocks llegan en el Bloque 22.
- **El código de la página viene sin indentación** (los cuerpos de función quedan pegados al margen). En esta guía está reindentado.
- **`langchain-classic` ya está instalado en `venv/`** porque llegó como dependencia, pero no aparece en `requirements.txt`. Para la entrega conviene agregarlo con `pip freeze > requirements.txt`; si no, otra persona que clone el repo tendrá el `ModuleNotFoundError`.

---

## 6. Cómo aplicarlo a este repositorio

### En `main` (ejercicio del curso)

El archivo de la actividad iría en `src/agente_con_herramientas.py`, junto a `cadena_tres_pasos.py` y `enrutamiento.py`. Debe tener el mismo dominio (Fonasa y el Registro Social de Hogares) y **dos herramientas con propósitos claramente distintos**. Por ejemplo:

| Herramienta | Cuándo usarla (docstring) | Datos |
|---|---|---|
| `buscar_requisitos_tramite(tramite: str) -> str` | "Usar cuando el usuario pregunta qué necesita o qué pasos sigue un trámite de Fonasa o del Registro Social de Hogares." | Un diccionario con claves como `"cambio de tramo"` y `"actualizar rsh"`. **Los textos los redactas tú**: no conviene que el agente o un modelo los inventen (Bloque 17). |
| `calcular(expresion: str) -> str` u otra herramienta de cálculo | "Usar cuando la pregunta requiere un cálculo numérico, como sumar ingresos del hogar." | No tiene datos legales: solo aritmética validada. |

Recomendaciones:
- **Prueba manual de cada herramienta:** una consulta que dispare `buscar_requisitos_tramite` y otra que dispare el cálculo, cada una con su `assert` sobre `intermediate_steps[0][0].tool`.
- **Prueba sin herramienta:** un saludo ("hola, ¿en qué me puedes ayudar?") debería dejar `intermediate_steps == []`.
- **Si la clave no se encuentra**, la herramienta devuelve un texto como "No tengo información sobre ese trámite" y no lanza una excepción.
- **Sin RUT:** ninguna herramienta debe pedir ni recibir RUT ni datos personales.

### En `proyecto_asistente_social` (la aplicación)

Según la lección 1, la app **no debe pasarse a un agente todavía**: `app/peticiones.py` tiene dos caminos (`normativa` y `conversacional`) y ambos se conocen de antemano. Para ese caso el curso recomienda `RunnableBranch`, que es más barato, más predecible y más fácil de probar.

Un agente tendría sentido más adelante, si la ruta `normativa` necesita decidir **qué** consultar y **en qué orden**. Por ejemplo: buscar requisitos, después buscar la oficina y después calcular algo con el resultado. En ese caso:
- El agente reemplazaría solo la ruta `normativa`, dentro de la misma bifurcación.
- Seguiría envuelto en `con_respaldo(...)` del Bloque 20.
- Las herramientas se probarían con mocks igual que las cadenas, y el costo se presupuestaría como un **rango** de llamadas, no como un número fijo.

---

**Siguiente:** Bloque 22, herramienta personalizada y memoria entre interacciones.
