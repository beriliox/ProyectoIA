# Bloque 20: manejo de errores por paso en el flujo orquestado

Clase del 4 de noviembre de 2026. Esta guía explica el Bloque 20 del curso (Módulo 2, Unidad 2.3), que tiene tres páginas y cierra la unidad:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Que un paso falle no tumbe todo el flujo | [15659](https://learning-pro.skillnest.com/mod/page/view.php?id=15659) |
| 2 | Checklist de orquestación: qué se revisa | [15699](https://learning-pro.skillnest.com/mod/page/view.php?id=15699) |
| 3 | Verifica la ejecución de tu chain de extremo a extremo **[Core]** | [15700](https://learning-pro.skillnest.com/mod/page/view.php?id=15700) |

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

El Bloque 19 dejó un flujo que clasifica y elige una ruta, pero que solo funciona si todo sale bien. Si cualquier paso lanza una excepción (por ejemplo, un error de red al llamar al modelo), esa excepción sube hasta quien llamó a `.invoke()` y detiene el programa completo, sin dar ninguna respuesta.

Es el mismo problema que `con_reintento` resolvió en el Módulo 2, pero ahora en un flujo de varios pasos: un fallo en cualquier punto tumba todo el flujo, no solo esa llamada.

El bloque agrega dos protecciones que se complementan:

```
              try/except en procesar_mensaje_seguro (red de seguridad general)
 ┌──────────────────────────────────────────────────────────────────────────┐
 │                                                                          │
 │  mensaje ─► clasificación ─► RunnableBranch ─┬─► cadena_queja ──┐        │
 │                │                             │   .with_fallbacks│        │
 │                │ si falla aquí, solo         ├─► cadena_sugerencia        │
 │                │ el try/except lo atrapa     └─► cadena_pregunta (default)│
 │                ▼                                                         │
 └──────────────────────────────────────────────────────────────────────────┘
```

| Técnica | Dónde va | Cuándo usarla |
|---|---|---|
| `with_fallbacks` | En un paso específico | El paso tiene una alternativa razonable y quieres que el resto del flujo siga normal. |
| `try/except` alrededor de `.invoke()` | Alrededor de toda la chain | Red de seguridad final, para cualquier fallo que no anticipaste. |

No compiten: lo normal es usar `with_fallbacks` en los pasos que pueden fallar de forma predecible, y un `try/except` general por si acaso.

---

## 2. Lección 1: que un paso falle no tumbe todo el flujo

### `with_fallbacks`: una alternativa cuando un paso falla

`with_fallbacks` envuelve cualquier pieza de una chain (un paso o la chain completa) con una lista de alternativas. Si la pieza principal lanza una excepción, LangChain prueba la siguiente de la lista, en orden.

```python
from langchain_core.runnables import RunnableLambda

respuesta_generica = RunnableLambda(
    lambda x: "Gracias por tu mensaje. Un miembro de nuestro equipo te va a responder pronto."
)

cadena_queja_segura = cadena_queja.with_fallbacks([respuesta_generica])
```

- El fallback **recibe la misma entrada** que la pieza principal (aquí, `{"mensaje": ...}`).
- El fallback no tiene que ser un texto fijo: puede ser otra chain completa, incluso con otro modelo.

### Probarlo forzando el fallo

Para no esperar a que el modelo falle solo, se fuerza el fallo con una pieza que siempre lanza una excepción:

```python
def fallar_a_proposito(x):
    raise Exception("Error de red simulado")

cadena_rota = RunnableLambda(fallar_a_proposito)
cadena_rota_segura = cadena_rota.with_fallbacks([respuesta_generica])

print(cadena_rota_segura.invoke({"mensaje": "la app se cierra sola"}))
# Gracias por tu mensaje. Un miembro de nuestro equipo te va a responder pronto.
```

`cadena_rota` no tiene relación con `cadena_queja`: solo existe para obligar a que se ejecute el fallback. Sin `.with_fallbacks(...)`, esa misma línea lanzaría la excepción.

### Varios fallbacks, en orden

La lista puede tener más de un elemento. LangChain los prueba en orden y **se detiene en el primero que funciona**:

```python
modelo_secundario = ChatGoogleGenerativeAI(model="gemini-3.8-flash-lite")

cadena_queja_con_modelo_secundario = (
    PromptTemplate.from_template(
        "Responde a esta queja con empatía, reconociendo el problema "
        "antes de ofrecer una solución:\n\n{mensaje}"
    )
    | modelo_secundario
    | StrOutputParser()
)

cadena_queja_segura = cadena_queja.with_fallbacks(
    [cadena_queja_con_modelo_secundario, respuesta_generica]
)
```

El orden va de la alternativa **más parecida al camino normal** (otro modelo, más simple y con más probabilidad de estar disponible) a la **más básica** (el texto fijo).

### `try/except` alrededor de toda la chain

`with_fallbacks` protege un paso puntual. Para tener una red de seguridad sin importar en qué paso falle, se usa un `try/except` tradicional alrededor de `.invoke()`:

```python
def procesar_mensaje_seguro(mensaje):
    try:
        return cadena_con_enrutamiento.invoke({"mensaje": mensaje})
    except Exception as error:
        print(f"Error procesando mensaje: {error}")
        return "No pudimos procesar tu mensaje en este momento. Intenta de nuevo más tarde."
```

Aquí `except Exception` es intencionalmente más amplio que los `ValueError` y `TimeoutError` del cliente del Módulo 2. El objetivo no es distinguir errores, sino que **ningún fallo deje a quien usa la chain sin respuesta**.

### `logging` en vez de `print()`

`print()` sirve mientras desarrollas, pero en un flujo que corre sin nadie mirando la consola, el mensaje se pierde. `logging` le agrega un nivel de severidad y se puede enviar a un archivo o a un servicio externo:

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# dentro del except:
logger.error(f"Error procesando mensaje: {error}")
# ERROR:__main__:Error procesando mensaje: Error de red simulado
```

Mientras desarrollas, usa `logger.exception(...)`: guarda el mismo mensaje y además el traceback completo, así un `except Exception` no te esconde un error de programación tuyo (por ejemplo, un `NameError`).

### Errores típicos

| Problema | Causa y solución |
|---|---|
| `ValidationError` de pydantic al crear el modelo: "API key required for Gemini Developer API…" | No es un `KeyError`: falta la llave. Revisa `.env` y que `load_dotenv()` se ejecute **antes** de crear el modelo. |
| `with_fallbacks` no hace nada si el modelo se queda colgado | Por defecto solo reacciona a excepciones (`exceptions_to_handle=(Exception,)`), no a demoras. Usa `ChatGoogleGenerativeAI(model=..., timeout=10)` para que la demora se convierta en excepción. |
| El `except Exception` oculta un error tuyo | Cambia `logger.error` por `logger.exception` mientras desarrollas. |
| `ModuleNotFoundError` | `pip install langchain-google-genai python-dotenv`. |

---

## 3. Lección 2: checklist de orquestación

### Qué debe cubrir la revisión

Cada celda de la derecha pide **al menos dos verificaciones**:

| Pieza | Qué se revisa |
|---|---|
| Clasificación | Que siempre devuelva una categoría esperada, ya normalizada. Que un texto vacío o ambiguo no rompa el paso. |
| Bifurcación | Que cada condición tenga su prueba. Que la ruta por defecto también esté probada. |
| Cada ruta de destino | Que use un prompt realmente distinto a las demás. Que tenga su propio `with_fallbacks` o que la cubra el `try/except` general. |
| El flujo completo | Que un fallo en cualquier paso no detenga el programa sin respuesta. Que el resultado sea entendible incluso en el peor caso. |

### Qué no hace falta revisar

- **No hace falta un fallback en cada paso.** Un `with_fallbacks` en cada ruta de destino más un `try/except` general cubre la gran mayoría de los fallos reales. Agregar más capas rinde cada vez menos.
- **No hace falta probar todas las combinaciones de entrada.** Basta con una prueba por categoría, la ruta por defecto y un fallo simulado en al menos un paso.

### Manejar errores no es lo mismo que ocultarlos

Un `try/except` genérico sin haber revisado la tabla puede **parecer** robusto y no serlo: puede esconder un prompt mal armado o una categoría que nunca se clasifica bien detrás de un "no pudimos procesar tu mensaje". Cada fallo debe tener una respuesta razonable para el usuario **y** quedar registrado para quien mantiene el proyecto.

### Cuándo volver a correr el checklist

- Antes de cada merge que toque el flujo orquestado.
- Después de agregar una categoría o ruta nueva: cada pieza nueva hereda las cuatro filas.
- Cuando algo falla en producción de una forma no prevista: para ver si el checklist ya lo cubría (y la prueba estaba mal) o si es un caso nuevo.

### Nombres de prueba sugeridos

| Prueba | Qué verifica |
|---|---|
| `test_clasificacion_normaliza_antes_de_comparar` | `.strip().lower()` deja la categoría limpia, sin importar cómo la devuelva el modelo. |
| `test_enrutamiento_va_a_cadena_queja` | "queja" ejecuta `cadena_queja` y ninguna otra ruta. |
| `test_enrutamiento_va_a_cadena_pregunta` | "pregunta" ejecuta `cadena_pregunta`. |
| `test_enrutamiento_usa_default_ante_categoria_desconocida` | Una categoría desconocida cae en la ruta por defecto sin error. |
| `test_cadena_queja_usa_fallback_ante_fallo_del_modelo` | Si `cadena_queja` falla, se ejecuta la alternativa en vez de propagar la excepción. |
| `test_procesar_mensaje_seguro_no_propaga_excepciones` | Ningún fallo deja sin respuesta a quien llama a `procesar_mensaje_seguro`. |

El material muestra el código de dos de ellas en `test_orquestacion.py`:

```python
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from enrutamiento import construir_paso_clasificacion


def test_clasificacion_normaliza_antes_de_comparar():
    modelo_falso = MagicMock()
    modelo_falso.return_value = AIMessage(content=" Queja \n")
    resultado = construir_paso_clasificacion(modelo_falso).invoke({"mensaje": "algo salió mal"})
    assert resultado == "queja"


def test_cadena_queja_usa_fallback_ante_fallo_del_modelo():
    def fallar_a_proposito(x):
        raise Exception("Error de red simulado")

    respuesta_generica = RunnableLambda(lambda x: "respuesta de respaldo")
    cadena_segura = RunnableLambda(fallar_a_proposito).with_fallbacks([respuesta_generica])
    assert cadena_segura.invoke({"mensaje": "algo"}) == "respuesta de respaldo"
```

### Si una fila del checklist falla, arréglala donde nace

| Problema | Dónde se corrige |
|---|---|
| Clasificación o normalización | En el paso de clasificación (Bloque 19), no en el manejo de errores. |
| Una ruta sin fallback | En esa ruta específica, con `with_fallbacks`; no ampliando el `try/except` general. |
| Falta una prueba | Escribe la prueba primero: puede que el comportamiento ya sea correcto. |

"Arreglar todo desde el `try/except` general" oculta el síntoma sin corregir la causa.

### Problemas al probar

| Problema | Solución |
|---|---|
| Las pruebas tardan minutos o parecen colgadas | Usan el modelo real. Mockea `modelo`. |
| `modelo_falso.return_value` es un `str` | Debe ser un `AIMessage` real (visto en el Bloque 19). |
| La prueba del fallback pasa sin que el fallback se haya ejecutado | Para la pieza que falla, usa un `RunnableLambda` real que lance la excepción, no un `MagicMock()` genérico. |

---

## 4. Lección 3: la actividad [Core]

Verifica tu chain (Bloque 18, con enrutamiento del 19 y manejo de errores del 20) contra el checklist de la lección 2. Con esto se cierra la Unidad 2.3.

### Qué se entrega

1. **Al menos una ruta protegida con `with_fallbacks`**, con una respuesta razonable, no un simple "error".
2. **Una función de entrada con `try/except` alrededor de `.invoke()`**, que registre el error antes de devolver una respuesta segura.
3. **Una suite de pruebas que cubra el checklist completo**, con al menos una prueba que simule el fallo de un paso y confirme que el flujo responde.

### Las dos funciones nuevas en `enrutamiento.py`

Para poder inyectar piezas falsas en las pruebas, las dos funciones reciben lo que van a proteger como parámetro:

```python
def construir_cadena_queja_segura(cadena_queja):
    return cadena_queja.with_fallbacks([respuesta_generica])


def procesar_mensaje_seguro(cadena, mensaje):
    try:
        return cadena.invoke({"mensaje": mensaje})
    except Exception as error:
        print(f"Error procesando mensaje: {error}")
        return "No pudimos procesar tu mensaje en este momento. Intenta de nuevo más tarde."
```

La versión de la lección 1 leía `cadena_con_enrutamiento` directamente desde el módulo. Esta recibe la cadena como parámetro, igual que `construir_cadena_con_enrutamiento` en el Bloque 19.

### Las dos pruebas de la actividad

```python
from unittest.mock import MagicMock

from langchain_core.runnables import RunnableLambda

from enrutamiento import (
    construir_cadena_con_enrutamiento,
    construir_cadena_queja_segura,
    procesar_mensaje_seguro,
)


def test_cadena_queja_usa_fallback_ante_fallo_del_modelo():
    def fallar_a_proposito(x):
        raise ConnectionError("simulado")

    cadena_queja_segura = construir_cadena_queja_segura(RunnableLambda(fallar_a_proposito))
    resultado = cadena_queja_segura.invoke({"mensaje": "esto no funciona"})
    assert "equipo" in resultado.lower()


def test_procesar_mensaje_seguro_no_propaga_excepciones():
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.side_effect = ConnectionError("simulado")

    cadena_falsa = construir_cadena_con_enrutamiento(paso_clasificacion=clasificacion_falsa)
    resultado = procesar_mensaje_seguro(cadena_falsa, "mensaje de prueba")
    assert "no pudimos procesar" in resultado.lower()
```

- **La primera prueba** falla una **ruta**: la cubre su `with_fallbacks`.
- **La segunda prueba** falla la **clasificación**, antes de que `RunnableBranch` elija una ruta. Ningún `with_fallbacks` de las rutas la cubre: solo el `try/except` de `procesar_mensaje_seguro`. Es la fila "El flujo completo" del checklist.
- **`side_effect = ConnectionError(...)`** hace que el mock **lance** la excepción en vez de devolver un valor, igual que una llamada real que falla. Es la misma herramienta que `side_effect` con una lista del Bloque 18.

### Cómo se verifica

Responde que sí a las cuatro preguntas antes de entregar:

- [ ] ¿La clasificación tiene una prueba de normalización, además de las de enrutamiento?
- [ ] ¿Cada ruta tiene su prueba de enrutamiento, incluida la ruta por defecto?
- [ ] ¿Al menos una ruta tiene un `with_fallbacks` probado, y la prueba confirma que **se ejecutó el fallback**, no solo que no hubo excepción?
- [ ] ¿El `try/except` general tiene una prueba con un fallo **fuera de las rutas** (como la clasificación) que confirme que el flujo sigue respondiendo?

### Errores frecuentes

| Error | Por qué está mal |
|---|---|
| Un `except` que no registra nada | El flujo nunca se cae, pero tampoco avisa cuando algo anda mal. |
| Probar solo los fallos | Sin las pruebas del camino normal (Bloque 19) solo confirmas que falla de forma controlada, no que funciona. |
| Envolver todo en un `try/except` y darlo por terminado | Oculta errores reales detrás de un mensaje genérico. Complementa con fallbacks específicos. |
| Configurar `.invoke.side_effect` en un `MagicMock` | LangChain llama al mock con `__call__`, no con `.invoke()`. Configura `.side_effect` directamente o usa un `RunnableLambda`. |

### Entrega

```bash
git add enrutamiento.py test_orquestacion.py
git commit -m "agrega manejo de errores y verificación total"
git push
```

---

## 5. Inconsistencias del material

- **El código de `procesar_mensaje_seguro` en la página 3 mezcla tabulaciones y espacios.** Copiado tal cual lanza `TabError`/`IndentationError`. En esta guía está reindentado con espacios.
- **`construir_cadena_queja_segura` usa `respuesta_generica` sin recibirla.** Debe existir como variable global en `enrutamiento.py`, definida antes de llamar a la función.
- **La segunda prueba llama `construir_cadena_con_enrutamiento(paso_clasificacion=...)` con un solo argumento.** Solo funciona si las tres rutas tienen valores por defecto (`cadena_queja=None`, etc.). Con la firma de cuatro parámetros obligatorios, la prueba falla con `TypeError` antes de probar nada.
- **El texto dice que la primera prueba usa `side_effect = ConnectionError(...)`, pero el código usa un `RunnableLambda`.** El `side_effect` aparece recién en la segunda prueba.
- **Lección 2 menciona "el `print()` del ejemplo de la lección anterior" como registro**, pero la lección 1 recomienda reemplazarlo por `logging`. Usa `logger.error` o `logger.exception`.
- **El material usa `GEMINI_API_KEY` y modelos `gemini-3.8-flash` / `gemini-3.8-flash-lite`.** En este proyecto la variable es `API_KEY` y se pasa explícita con `api_key=API_KEY`, como en `src/cadena.py`.

---

## 6. Cómo aplicarlo a este repositorio

### En `main` (ejercicio del curso)

Estado de `src/enrutamiento.py` hoy:

- `construir_cadena_con_enrutamiento(paso_clasificacion, cadena_queja, cadena_sugerencia, cadena_pregunta)` tiene los cuatro parámetros **obligatorios**. Para que la segunda prueba del curso funcione, hay que darles valores por defecto o pasar rutas falsas explícitamente (recomendado: pasar `RunnableLambda` falsas, así la prueba no depende de rutas reales).
- **Cada ruta devuelve un diccionario** (`construir_ruta` agrega `respuesta` y `ruta`), pero el `respuesta_generica` del curso devuelve un **texto**. Si se usa tal cual como fallback, `mostrar()` falla con `TypeError` al hacer `resultado["mensaje"]`. El fallback debe devolver la misma forma que la ruta:

  ```python
  respuesta_generica = RunnableLambda(lambda datos: {
      **datos,
      "ruta": "respaldo",
      "respuesta": "Gracias por tu mensaje. Un miembro de nuestro equipo te va a responder pronto.",
  })
  ```

  Así la prueba del curso (`"equipo" in resultado.lower()`) se adapta a `"equipo" in resultado["respuesta"].lower()`.
- `tests/test_enrutamiento.py` está vacío. El curso pide las pruebas en `test_orquestacion.py`; en este repo irían en `tests/test_orquestacion.py`, importando desde `src.enrutamiento` (igual que `tests/test_cadena_tres_pasos.py`).
- Cobertura mínima para responder "sí" a las cuatro preguntas: normalización, una prueba por ruta (queja, sugerencia, pregunta), categoría desconocida, fallback de queja y fallo de clasificación. Son siete pruebas, todas con mocks.

### En `proyecto_final_demo` (la aplicación)

`app/peticiones.py` ya tiene la forma del Bloque 19 (`construir_atencion` recibe sus piezas), pero todavía no tiene protección:

| Pieza | Qué falta | Propuesta |
|---|---|---|
| Ruta `normativa` (`orientar`) | Si Gemini falla, `orientar` lanza `RuntimeError` y se cae todo. | `with_fallbacks` con un texto que diga que no se pudo consultar la normativa y que intente más tarde. **Nunca** un fallback que redacte normativa con otro modelo sin fuente: sería inventar beneficios. |
| Ruta `conversacional` | Igual. | `with_fallbacks` con un saludo fijo que explique en qué ayuda la app. |
| Clasificación | Si falla, ninguna ruta la cubre. | `atender()` con `try/except Exception` y `logger.exception`, devolviendo un mensaje seguro. Hoy ese papel lo cumple a medias el `except (ValueError, RuntimeError)` de `app/__main__.py`, que no atrapa otros tipos de error (por ejemplo, un `ConnectionError` o una excepción propia de `langchain_google_genai`). |
| Registro | Solo `print` en `app/llm.py`. | `logging` en `atender`; más adelante se puede guardar en la tabla `mensaje` con `intent`. |

El fallback de `normativa` conecta con el Bloque 17: los montos y tramos son justamente los datos donde un respaldo improvisado haría más daño, así que el respaldo correcto es **no responder sobre normativa**, no responder con un modelo más simple.

---

**Siguiente:** Bloque 21, chain vs. agente: en vez de un camino fijo (aunque bifurcado), un agente que decide qué herramientas usar y en qué orden.
