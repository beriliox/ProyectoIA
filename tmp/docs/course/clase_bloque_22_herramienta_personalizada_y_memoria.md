# Bloque 22: herramienta personalizada e integración al agente

Clase del 7 de noviembre de 2026. Esta guía explica el Bloque 22 del curso (Módulo 2, Unidad 2.4), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Cómo construir una herramienta personalizada para tu agente | [15704](https://learning-pro.skillnest.com/mod/page/view.php?id=15704) |
| 2 | Que tu agente recuerde: memoria entre interacciones | [15705](https://learning-pro.skillnest.com/mod/page/view.php?id=15705) |
| 3 | Tu herramienta personalizada, ya construida e integrada | [15706](https://learning-pro.skillnest.com/mod/page/view.php?id=15706) |

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

El agente del Bloque 21 tenía dos límites:

1. **Sus herramientas recibían un solo texto.** Con varios parámetros, el docstring general no le dice al modelo qué representa cada uno.
2. **Cada `invoke()` empezaba de cero.** Si preguntabas "¿y con el doble de peso?", el agente no sabía de qué envío hablabas.

El bloque resuelve cada límite con una pieza y después las junta:

```
                     RunnableWithMessageHistory  (memoria por session_id)
 ┌─────────────────────────────────────────────────────────────────────┐
 │  prompt: system │ chat_history │ human {entrada} │ agent_scratchpad  │
 │                       ▲                                 ▲           │
 │        turnos anteriores                razonamiento del turno actual│
 │                                                                     │
 │  AgentExecutor ─► herramientas:                                     │
 │                   • consultar_estado_envio_con_historial (args_schema)
 │                   • calcular_costo_envio                            │
 └─────────────────────────────────────────────────────────────────────┘
```

| Pieza | Qué resuelve | Lección |
|---|---|---|
| `args_schema` (Pydantic) | Describe y **valida** cada parámetro por separado | 1 |
| `@tool("nombre", ...)` | Le da a la herramienta un nombre claro en la traza | 1 |
| `RunnableWithMessageHistory` + `chat_history` | Hace que el agente recuerde la conversación por sesión | 2 |
| Agente completo + prueba de sesiones aisladas | Junta las piezas y verifica que no se mezclan usuarios | 3 |

---

## 2. Lección 1: herramienta personalizada

### `args_schema`: una descripción por parámetro

```python
from pydantic import BaseModel, Field
from langchain_core.tools import tool

class ArgumentosConsultaEnvio(BaseModel):
    numero_seguimiento: str = Field(
        description="Número de seguimiento del envío, por ejemplo 'AR12345'.",
    )
    incluir_historial: bool = Field(
        default=False,
        description="Si es True, incluye el historial completo de estados, no solo el actual.",
    )

ESTADOS = {
    "AR12345": {
        "actual": "en tránsito, llega en 2 días",
        "historial": ["recibido en depósito", "en tránsito"],
    },
}

@tool("consultar_estado_envio_con_historial", args_schema=ArgumentosConsultaEnvio)
def consultar_estado_envio_detallado(numero_seguimiento: str, incluir_historial: bool = False) -> str:
    """Consulta el estado de un envío, con la opción de incluir su historial completo."""
    envio = ESTADOS.get(numero_seguimiento)
    if envio is None:
        return f"No se encontró un envío con el número {numero_seguimiento}."
    if not incluir_historial:
        return envio["actual"]
    historial = ", ".join(envio["historial"])
    return f"{envio['actual']} (historial: {historial})"
```

- **`Field(description=...)`**: el modelo recibe una descripción por cada argumento, no solo el docstring de la función.
- **Nombre explícito** (`"consultar_estado_envio_con_historial"`): `consultar_estado_envio_detallado.name` pasa a ser ese texto, que es el que aparece en `Invoking: ...` y en `intermediate_steps[i][0].tool`, en vez del nombre de la función de Python. Conviene usarlo cuando el nombre de la función no es claro o cuando conviven herramientas parecidas.

### Probar la herramienta sin agente

```python
print(consultar_estado_envio_detallado.invoke({"numero_seguimiento": "AR12345", "incluir_historial": True}))
# en tránsito, llega en 2 días (historial: recibido en depósito, en tránsito)

print(consultar_estado_envio_detallado.invoke({"numero_seguimiento": "AR12345"}))
# en tránsito, llega en 2 días
```

### Validación automática

Pydantic valida los argumentos **antes** de ejecutar la función:

```python
consultar_estado_envio_detallado.invoke({"numero_seguimiento": "AR12345", "incluir_historial": "tal vez"})
# ValidationError: 1 validation error for ArgumentosConsultaEnvio
# incluir_historial
#   Input should be a valid boolean, unable to interpret input [type=bool_parsing, ...]
```

Es la misma idea de validar antes de confiar que viste en el Bloque 7, pero sin escribir el chequeo a mano.

### Buenas prácticas y cuándo **no** usar `args_schema`

- **Un propósito acotado:** consultar, calcular o buscar, pero no varias cosas según los parámetros.
- **Valores por defecto razonables:** `incluir_historial=False` permite que el agente omita el argumento en el caso común.
- **Errores manejados dentro de la herramienta**, como en el Bloque 21.
- **No usarlo en herramientas de un solo parámetro**, como `calcular(expresion: str)`. Ahí basta con el tipo anotado y un buen docstring; una clase extra solo suma código.

### Errores comunes

| Error | Causa |
|---|---|
| `ValidationError ... Field required` | Falta un campo obligatorio, o **el nombre del campo en el `BaseModel` no coincide con el parámetro de la función** |
| `ValidationError ... bool_parsing` / `int_parsing` | El valor no se puede convertir al tipo declarado. El campo problemático aparece en el mensaje |
| `TypeError: 'StructuredTool' object is not callable` | Llamaste `mi_herramienta(x=...)`. Una vez decorada, se usa `.invoke({...})` |

---

## 3. Lección 2: memoria entre interacciones

### El problema

```python
ejecutor_agente.invoke({"entrada": "¿Cuánto cuesta enviar un paquete de 2kg a 300km?"})
ejecutor_agente.invoke({"entrada": "¿Y cuánto costaría con el doble de peso?"})  # ¿de qué envío?
```

No es un error. El `agent_scratchpad` guarda el razonamiento **dentro de un `invoke()`**, no entre una llamada y la siguiente.

### `RunnableWithMessageHistory`

```python
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory

historiales = {}

def obtener_historial(session_id: str):
    if session_id not in historiales:
        historiales[session_id] = InMemoryChatMessageHistory()
    return historiales[session_id]

agente_con_memoria = RunnableWithMessageHistory(
    ejecutor_agente,
    obtener_historial,
    input_messages_key="entrada",          # debe coincidir con {entrada} del prompt
    history_messages_key="chat_history",   # debe coincidir con MessagesPlaceholder("chat_history")
)
```

- **`session_id` separa conversaciones:** dos usuarios con ids distintos tienen historiales distintos aunque usen el mismo agente.
- **Aviso esperado en consola:** `LangChainDeprecationWarning`, que sugiere usar la persistencia de LangGraph. Es un aviso, no un error, y el curso sigue usando esta clase porque no obliga a reescribir el agente.

### El prompt necesita un segundo `MessagesPlaceholder`

```python
prompt_agente = ChatPromptTemplate.from_messages([
    ("system", "Eres un asistente que responde preguntas usando las herramientas disponibles cuando las necesites."),
    MessagesPlaceholder("chat_history"),      # lo que se dijo ANTES
    ("human", "{entrada}"),
    MessagesPlaceholder("agent_scratchpad"),  # el razonamiento de ESTE turno
])
```

El orden importa: `chat_history` va **antes** del mensaje humano y `agent_scratchpad` va **después**.

### Usarlo: `config` con `session_id`

```python
config = {"configurable": {"session_id": "cliente_123"}}

r1 = agente_con_memoria.invoke({"entrada": "¿Cuánto cuesta enviar un paquete de 2kg a 300km?"}, config)
# El costo estimado es de $1640.00.

r2 = agente_con_memoria.invoke({"entrada": "¿Y cuánto costaría con el doble de peso?"}, config)
# Con el doble de peso (4kg), el costo estimado sería de $1880.00.

print(list(r2.keys()))
# ['entrada', 'chat_history', 'output', 'intermediate_steps']
```

El resultado tiene las mismas claves de siempre (`output`, `intermediate_steps`), más la `entrada` y el `chat_history` que se usó en esa llamada.

### Memoria y costo

Cada turno **reinyecta todo el historial**, así que el turno 10 envía mucho más texto que el turno 2:

```
Turno 1: P1
Turno 2: P1, R1, P2
Turno 3: P1, R1, P2, R2, P3   ...
```

Después del turno 1, `len(obtener_historial(sid).messages)` vale 2, y después del turno 2 vale 4. Si registras el costo de cada llamada (`registrar_costo`, Módulo 2), registra también ese largo. Así puedes explicar por qué una conversación larga cuesta más por turno.

### Lo que la memoria **no** resuelve

- **No sobrevive a un reinicio.** `InMemoryChatMessageHistory` vive en la memoria del proceso.
- **No reemplaza el estado del sistema.** Recordar que se habló de un envío no significa que ese envío exista.
- **Crece sin límite.** Las estrategias de resumen quedan fuera del alcance de esta lección.

Para terminar una sesión:

```python
def cerrar_sesion(session_id: str):
    historiales.pop(session_id, None)   # no falla si ya no existe
```

Sin este paso, un servicio de larga duración acumula un historial por cada `session_id` que haya visto.

### Errores frecuentes

| Síntoma | Causa |
|---|---|
| `ValueError: Missing keys ['session_id'] in config['configurable']` | Llamaste `invoke` sin el `config` o sin `session_id` |
| `KeyError: Input to ChatPromptTemplate is missing variables {'chat_history'}` | `history_messages_key` no coincide con el nombre del `MessagesPlaceholder` |
| **Responde normal, pero el historial queda vacío.** En la consola solo aparece `Error in RootListenersTracer.on_chain_end callback: KeyError('input')` | `input_messages_key` no coincide con la clave de la entrada. **Es silencioso**: verifica que `len(obtener_historial(sid).messages)` crezca en cada turno |

---

## 4. Lección 3: el agente completo, integrado

El archivo se organiza en tres bloques con responsabilidades separadas, igual que el enrutamiento del Bloque 19:

| Bloque | Contenido | Qué cambias aquí |
|---|---|---|
| 1. Herramientas | `ArgumentosConsultaEnvio`, `consultar_estado_envio_detallado` y `calcular_costo_envio` | Agregar una cuarta herramienta |
| 2. Agente | Prompt con `chat_history` + `agent_scratchpad`, `create_tool_calling_agent` y `AgentExecutor(return_intermediate_steps=True)` | Las instrucciones o la configuración del ejecutor |
| 3. Memoria | `historiales`, `obtener_historial` y `RunnableWithMessageHistory` | Dónde se guarda el historial |

Cambios respecto del Bloque 21:
- Argumentos estructurados con `args_schema`.
- Un segundo `MessagesPlaceholder` (`chat_history`).
- Cada `invoke()` necesita un `config` con `session_id`.

### Prueba 1: dos turnos en la misma sesión

```python
config = {"configurable": {"session_id": "cliente_456"}}

agente_con_memoria.invoke({"entrada": "¿Cuál es el estado del envío AR12345, con su historial?"}, config)
# El envío AR12345 está en tránsito, llega en 2 días. Su historial es: recibido en depósito, en tránsito.

agente_con_memoria.invoke({"entrada": "¿Y ese mismo envío ya fue entregado?"}, config)
# No, el envío AR12345 todavía no fue entregado; está en tránsito.
```

En el segundo turno se ven las dos piezas trabajando juntas:
- **`chat_history`** le recuerda al agente que se habla de `AR12345`.
- **`args_schema`** le permite volver a consultar ese envío sin ambigüedad.

### Prueba 2: dos sesiones **no** se mezclan

```python
config_cliente_1 = {"configurable": {"session_id": "cliente_1"}}
config_cliente_2 = {"configurable": {"session_id": "cliente_2"}}

agente_con_memoria.invoke({"entrada": "Estoy preguntando por el envío AR12345."}, config_cliente_1)
resultado = agente_con_memoria.invoke({"entrada": "¿De qué envío te pregunté?"}, config_cliente_2)
print(resultado["output"])
# No mencionaste ningún envío en esta conversación todavía.

# len(obtener_historial("cliente_1").messages) == 2
# len(obtener_historial("cliente_2").messages) == 2
```

Esta prueba **no es opcional**. Si `cliente_2` recibe algo de `cliente_1`, los datos de un usuario se filtran a otro.

### Checklist de cierre del Bloque 22

- [ ] Cada herramienta con **más de un parámetro** tiene `args_schema` con una descripción por campo.
- [ ] El prompt tiene `chat_history` **antes** del mensaje humano y `agent_scratchpad` **después**.
- [ ] Probaste una conversación de **dos turnos** con el mismo `session_id`, y el segundo turno usa información del primero.
- [ ] Probaste que dos `session_id` distintos **no** comparten historial.

### Pasar a almacenamiento real

Mientras `obtener_historial` devuelva un historial de mensajes compatible con LangChain, el prompt, el agente y `RunnableWithMessageHistory` no cambian:

```python
def obtener_historial(session_id: str):
    # leer y escribir en una base de datos, indexando por session_id
    return HistorialPersistente(session_id)
```

`HistorialPersistente` es ilustrativo: el curso no lo define.

### Problemas al integrar

| Síntoma | Causa |
|---|---|
| `NameError: name 'modelo'` o `'calcular_costo_envio' is not defined` | Falta la configuración inicial. `calcular_costo_envio` viene del Bloque 21 |
| `ImportError` en `AgentExecutor` | Hay que importarlo de `langchain_classic.agents` |
| 401 o 403 al invocar | La clave es inválida o venció |
| Dos sesiones que parecen mezclarse | Casi siempre es un `config` equivocado o un `session_id` repetido, no un bug de la librería |

---

## 5. Inconsistencias del material

- **La herramienta integrada no dice cuándo usarla.** El docstring de `consultar_estado_envio_detallado` solo dice qué hace, sin el "Usar cuando…" que el Bloque 21 exigía. Conviene agregarlo.
- **El script completo no coincide con el bloque 2.** El bloque 2 de la lección 3 crea el `AgentExecutor` con `verbose=True, return_intermediate_steps=True`, pero el script completo lo crea sin esas opciones. Sin `return_intermediate_steps`, no puedes verificar qué herramienta se eligió.
- **El material mezcla dos versiones de `calcular_costo_envio`.** El script de la lección 2 devuelve `"...$1640.00"` sin punto final y la lección 3 lo devuelve con punto.
- **El modelo es `gemini-2.0-flash` y la variable es `GEMINI_API_KEY`.** En este repo se usa `gemini-3.1-flash-lite` con `api_key=os.getenv("API_KEY")`.
- **El código de la página viene sin indentación.** En esta guía está reindentado.
- **`RunnableWithMessageHistory` está deprecada** (el curso lo avisa). La alternativa es LangGraph (`langgraph` ya está en `requirements.txt`), pero el bloque no la cubre.

---

## 6. Cómo aplicarlo a este repositorio

### En `main` (ejercicios del curso)

En `src/` ya hay dos agentes. Esto es lo que les falta o lo que conviene corregir:

**`src/agente_con_herramientas.py` (Bloque 21)**
- **Bug:** `permitido = set("0123456789+-*/().")` no incluye el **espacio**. Por eso `calcular("340 + 215")` devuelve "Expresión no permitida". La versión del curso usa `"0123456789+-*/(). "`.
- No tiene `return_intermediate_steps=True`, así que no se puede verificar la herramienta elegida (paso 2 de la actividad del Bloque 21).

**`src/agente_con_memoria.py` (base para el Bloque 22)**
- **Todavía no tiene memoria.** Le falta `RunnableWithMessageHistory`, `obtener_historial` y `MessagesPlaceholder("chat_history")` antes de `("human", "{entrada}")`. Además, `probar()` tendría que recibir un `session_id` y pasar el `config`.
- **El prompt nombra una herramienta que no existe.** Dice "usa consultar_producto", pero la herramienta se llama `consultar_precio`. Hay que cambiar uno de los dos nombres o fijarlo con `@tool("consultar_producto")`.
- **`cotizar_compra(precio_unitario, cantidad)` tiene dos parámetros**, así que es candidata a `args_schema`, por ejemplo con `Field(gt=0)` en ambos. Así Pydantic rechaza los valores `<= 0` y el `if` manual queda solo como respaldo.
- **El archivo lee `GEMINI_API_KEY`**, mientras el resto del repo usa `API_KEY`. Si en `.env` solo tienes `API_KEY`, el archivo falla con `ValueError` al iniciar.
- **El manejo de `salida` como lista de bloques está bien.** Con Gemini, `output` a veces viene como una lista de `{"type": "text", ...}` y no como `str`, algo que el curso no menciona.

Para el checklist, el bucle `while` del `__main__` sirve como prueba manual de los dos turnos. La prueba de **sesiones aisladas** se puede hacer con dos `config` distintos y revisando `len(obtener_historial(...).messages)`.

### En `proyecto_asistente_social` (la aplicación)

La app sigue sin agente, por la recomendación del Bloque 21: sus rutas se conocen de antemano. Aun así, el Bloque 22 deja dos ideas que sí se aplican:

| Idea | Cómo encaja en la app | Cuidado |
|---|---|---|
| **Memoria por `session_id`** | `RunnableWithMessageHistory` también envuelve **chains**, no solo agentes. `atender(consulta, session_id)` permitiría preguntas de seguimiento ("¿y si estoy en el tramo B?"). Cuando llegue FastAPI (Módulo 3), cada usuario tendría su propio `session_id`. | Necesita la prueba de sesiones aisladas. El historial guarda lo que la persona cuenta de su situación (ingresos, salud), y la app ya evita pedir RUT, así que conviene `cerrar_sesion` al terminar y no persistirlo sin decidirlo antes. |
| **Costo por turno** | La ruta `normativa` hace 3 llamadas. Con memoria, cada una reinyectaría el historial completo. | Si se agrega memoria, inyectarla solo al paso que la necesita (por ejemplo, extraer la situación), no a los tres. |

---

**Siguiente:** Bloque 23, límites de autonomía y supervisión humana del agente.
