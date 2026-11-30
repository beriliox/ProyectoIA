# Bloque 18: primer chain de tres pasos con LangChain

Clase del 2 de noviembre de 2026. Esta guía explica el Bloque 18 del curso (Módulo 2, Unidad 2.3), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Las piezas de LangChain: templates que se parametrizan | [15653](https://learning-pro.skillnest.com/mod/page/view.php?id=15653) |
| 2 | Un chain de tres pasos, armado en vivo | [15654](https://learning-pro.skillnest.com/mod/page/view.php?id=15654) |
| 3 | Construye tu chain de al menos tres pasos encadenados **[Actividad práctica]** | [15655](https://learning-pro.skillnest.com/mod/page/view.php?id=15655) |

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

Hasta el Bloque 17 trabajaste con tu **propio cliente**, escrito a mano: `armar_peticion`, `enviar_peticion`, `con_reintento`, `registrar_costo` y `consultar_modelo`. Ese cliente hace bien **una llamada a la vez**.

El problema aparece cuando quieres **encadenar** llamadas: que la respuesta de la primera se convierta en parte del prompt de la segunda. Hacerlo a mano significa pegar textos, dar formato a cada prompt intermedio y manejar los errores de cada paso.

**LangChain** es un framework que formaliza ese patrón con piezas reutilizables:

| Pieza | Qué hace | Equivalente en tu cliente |
|---|---|---|
| `PromptTemplate` | Plantilla con huecos `{variable}` que se rellenan en cada llamada. | Las f-strings con que armabas el prompt. |
| `ChatGoogleGenerativeAI` | Habla con la API de Gemini. | `consultar_modelo` / `enviar_peticion`. |
| `StrOutputParser` | Convierte la respuesta del modelo en un `str` simple. | `extraer_texto`. |
| Operador `\|` | Une las piezas: la salida de una es la entrada de la siguiente. | El código que pasaba variables a mano entre llamadas. |

```
{"texto": ...}
   │
   ├─ plantilla_extraccion | modelo | StrOutputParser()      → "punto 1\npunto 2\npunto 3"
   │     └─ lambda puntos: {"puntos": puntos}
   │
   ├─ plantilla_simplificacion | modelo | StrOutputParser()  → "texto en lenguaje simple"
   │     └─ lambda texto_simple: {"texto_simple": texto_simple}
   │
   └─ plantilla_formato | modelo | StrOutputParser()         → "- viñeta 1\n- viñeta 2"
```

---

## 2. Lección 1: las piezas de LangChain

### Instalación

LangChain no trae ningún proveedor por defecto: cada modelo tiene su propio paquete. Necesitas los dos:

```bash
pip install langchain langchain-google-genai
```

- `langchain`: las piezas genéricas (templates, chains, parseo de salidas).
- `langchain-google-genai`: la clase que sabe hablar con Gemini.

### `PromptTemplate`: separar la plantilla de los valores

```python
from langchain_core.prompts import PromptTemplate

plantilla = PromptTemplate.from_template(
    "Explica el concepto de {tema} en un párrafo, "
    "para alguien que recién empieza en {area}."
)

prompt = plantilla.invoke({"tema": "tokenización", "area": "procesamiento de texto"})
print(prompt.text)
# Explica el concepto de tokenización en un párrafo, para alguien que recién empieza en procesamiento de texto.
```

`invoke` reemplaza cada `{tema}` y `{area}` por su valor y devuelve un prompt listo para enviar. Separar la plantilla de los valores es lo que permite **reutilizar el mismo prompt con distintas entradas**.

> **Concepto Python: diccionario.** `{"tema": "tokenización"}` es un `dict`: pares *clave → valor*. LangChain busca en el diccionario la clave con el mismo nombre que cada hueco `{...}` de la plantilla.

**Si falta una variable, falla antes de llamar al modelo:**

```python
plantilla.invoke({"tema": "tokenización"})
# KeyError mencionando 'area' (el texto exacto varía según la versión de langchain-core)
```

Esto es una ventaja: un `KeyError` inmediato es mucho más fácil de diagnosticar que un prompt con un `{area}` literal llegando al modelo y produciendo una respuesta rara sin ningún error visible.

### `ChatGoogleGenerativeAI`: el modelo

```python
from langchain_google_genai import ChatGoogleGenerativeAI

modelo = ChatGoogleGenerativeAI(model="gemini-3.8-flash")
respuesta = modelo.invoke("¿Qué es un token?")
print(respuesta.content)
```

- No se pasa `google_api_key`: la clase busca `GOOGLE_API_KEY` y, como respaldo, `GEMINI_API_KEY` en las variables de entorno.
- No hay `requests.post` ni manejo de códigos de estado: la clase hace por dentro lo que tú escribiste en `enviar_peticion` (Bloque 12).
- La respuesta es un **objeto** (un `AIMessage`); el texto está en `.content`.

### `temperature`: cuánta variación tiene la respuesta

Es un parámetro que tu cliente del Módulo 2 no tenía:

```python
modelo_preciso = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0)
```

| Valor | Efecto | Útil para |
|---|---|---|
| `0` | Respuestas casi idénticas ante el mismo prompt. | Clasificar, extraer datos. |
| Cercano a `1` | Respuestas más variadas. | Redactar un borrador, generar ideas. |

No hay un valor correcto para toda la chain: es común usar `temperature=0` en el paso de clasificación y un valor más alto en el de redacción.

> El curso usa `gemini-3.8-flash` en casi todos los ejemplos, pero `gemini-2.0-flash` en el de `temperature`. Usa el mismo modelo que en el resto de tu proyecto.

### La primera pieza combinada: `plantilla | modelo`

```python
cadena_simple = plantilla | modelo
respuesta = cadena_simple.invoke({"tema": "embeddings", "area": "búsqueda semántica"})
print(respuesta.content)
```

El operador `|` (como la "tubería" de la terminal) hace en un solo paso las dos cosas: arma el prompt y se lo pasa al modelo. Esto ya es "encadenar" en miniatura.

### Errores frecuentes (lección 1)

| Error | Causa | Solución |
|---|---|---|
| `API key required for Gemini Developer API...` al crear el modelo | No hay `GOOGLE_API_KEY` ni `GEMINI_API_KEY` en el entorno. | `export GEMINI_API_KEY='tu-clave'` (Mac/Linux) o `set GEMINI_API_KEY=tu-clave` (Windows). |
| No quieres exportarla cada vez | | `pip install python-dotenv`, archivo `.env` con `GEMINI_API_KEY=tu-clave`, y `load_dotenv()` al inicio del script. |
| `ModuleNotFoundError: No module named 'langchain_google_genai'` | Instalaste fuera del entorno virtual activo. | Activa el `venv` antes de `pip install` y antes de ejecutar. |
| Errores de cuota (429) | LangChain no cambia los límites de la API. | Los mismos que viste en el Bloque 13: espacia las llamadas. |

---

## 3. Lección 2: un chain de tres pasos, armado en vivo

### Diseñar antes de programar

El ejemplo convierte un texto largo en una lista de viñetas lista para publicar. Cada paso tiene **una sola responsabilidad**:

| Paso | Responsabilidad | Entrada | Salida |
|---|---|---|---|
| 1. Extraer | Devolver solo las 3 ideas centrales, sin desarrollarlas. | `{texto}` | puntos clave |
| 2. Simplificar | Reformular para una audiencia general, sin jerga. | `{puntos}` | texto simple |
| 3. Formatear | Convertir en una lista corta de viñetas markdown. | `{texto_simple}` | lista final |

Esta lección suma un paquete:

```bash
pip install python-dotenv
```

### Los tres pasos por separado

```python
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()
modelo = ChatGoogleGenerativeAI(model="gemini-3.8-flash")

plantilla_extraccion = PromptTemplate.from_template(
    "Lee el siguiente texto y devuelve solo sus 3 puntos "
    "clave, uno por línea, sin desarrollarlos:\n\n{texto}"
)
paso_extraccion = plantilla_extraccion | modelo | StrOutputParser()

plantilla_simplificacion = PromptTemplate.from_template(
    "Reescribe estos puntos en lenguaje simple, sin jerga "
    "técnica, para alguien sin conocimientos previos:\n\n{puntos}"
)
paso_simplificacion = plantilla_simplificacion | modelo | StrOutputParser()

plantilla_formato = PromptTemplate.from_template(
    "Convierte este texto en una lista de viñetas markdown, "
    "de máximo 3 líneas, sin introducción:\n\n{texto_simple}"
)
paso_formato = plantilla_formato | modelo | StrOutputParser()
```

**`StrOutputParser` es la pieza nueva:** convierte la respuesta del modelo (un objeto con `.content`) en un `str` simple. Se necesita en **cada paso intermedio**, porque el siguiente paso espera texto plano, no un objeto.

### Probar cada paso antes de encadenarlo

Si encadenas tres pasos que nunca probaste por separado y algo falla, no sabes cuál fue. Prueba uno por uno con el mismo texto:

```python
puntos = paso_extraccion.invoke({"texto": texto_prueba})
print(puntos)
print(type(puntos))        # <class 'str'>

simple = paso_simplificacion.invoke({"puntos": puntos})
print(type(simple))        # <class 'str'>

formato = paso_formato.invoke({"texto_simple": simple})
print(type(formato))       # <class 'str'>
```

El `print(type(...))` no está de más: si ves un objeto con `.content` en vez de `str`, olvidaste `StrOutputParser` en ese paso.

### Encadenar: el problema del "pegamento"

Cada paso **recibe** un diccionario con una clave específica (`texto`, `puntos`, `texto_simple`), pero **devuelve** un string suelto. Hace falta una función corta entre pasos que envuelva el string en el diccionario que espera el siguiente:

```python
cadena_tres_pasos = (
    plantilla_extraccion
    | modelo
    | StrOutputParser()
    | (lambda puntos: {"puntos": puntos})
    | plantilla_simplificacion
    | modelo
    | StrOutputParser()
    | (lambda texto_simple: {"texto_simple": texto_simple})
    | plantilla_formato
    | modelo
    | StrOutputParser()
)

resultado = cadena_tres_pasos.invoke({"texto": texto_largo})
print(resultado)
```

> **Concepto Python: `lambda`.** Es una función de una sola línea, sin nombre. `lambda puntos: {"puntos": puntos}` es lo mismo que:
> ```python
> def envolver(puntos):
>     return {"puntos": puntos}
> ```

Una sola llamada a `.invoke()` dispara los tres pasos en orden, cada uno con **su propia llamada al modelo** (3 llamadas = 3 veces el costo y 3 oportunidades de recibir un 429).

### `RunnableLambda`: la lambda con nombre

El operador `|` envuelve automáticamente cualquier función suelta en un `RunnableLambda`. Para una función más larga o reutilizable, puedes envolverla tú:

```python
from langchain_core.runnables import RunnableLambda

envolver_en_puntos = RunnableLambda(lambda puntos: {"puntos": puntos})
```

Las dos formas funcionan igual. La lambda inline es más rápida de escribir; la versión con nombre es más fácil de leer y probar por separado.

### Errores frecuentes (lección 2)

| Error | Qué pasa |
|---|---|
| **Clave mal escrita en una lambda.** `lambda puntos: {"punto": puntos}` | El siguiente paso lanza `KeyError` mencionando `puntos`. La clave tiene que coincidir **exactamente** con el hueco de la plantilla. |
| **Olvidar `StrOutputParser` en un paso intermedio** | **No lanza error.** El objeto completo se convierte a texto (`content='...' additional_kwargs={} response_metadata={}...`) y todo eso queda pegado dentro del siguiente prompt. Es un bug silencioso: por eso se revisa `type(...)` en cada paso. |

---

## 4. Lección 3: construye tu chain (actividad práctica)

### Qué se pide

Un archivo, por ejemplo `cadena_tres_pasos.py`, con:

1. **Al menos tres `PromptTemplate` distintos**, cada uno con una responsabilidad clara, descrita en una frase.
2. **Los tres pasos conectados con `|`**, con `StrOutputParser` y las funciones intermedias necesarias.
3. **Una corrida completa de punta a punta** con un caso de entrada **real**, no un texto de prueba trivial.

El caso debe tener sentido para **tu** proyecto, no ser una copia del ejemplo de la lección.

### Configuración

`requirements.txt` con al menos:

```
langchain
langchain-google-genai
python-dotenv
pytest
```

La `GEMINI_API_KEY` va en `.env`, cargada con `load_dotenv()`, y `.env` va en `.gitignore`.

### Esqueleto esperado

```python
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser


def construir_cadena(modelo):
    # Arma tus PromptTemplate, tus pasos y el encadenamiento con "|".
    # Devuelve la chain armada, SIN ejecutarla, para poder inyectar
    # un mock en las pruebas.
    ...


if __name__ == "__main__":
    load_dotenv()
    modelo = ChatGoogleGenerativeAI(model="gemini-3.8-flash")
    cadena = construir_cadena(modelo)
    resultado = cadena.invoke({...})
    print(resultado)
```

La clave del diseño: **el modelo entra como parámetro**. Si lo creas dentro de `construir_cadena`, no puedes reemplazarlo por un mock en las pruebas.

> **Concepto Python: `if __name__ == "__main__":`.** El bloque solo se ejecuta cuando corres el archivo directamente (`python cadena_tres_pasos.py`), no cuando otro archivo lo importa (como hace `pytest`). Así las pruebas importan `construir_cadena` sin gastar tokens.

### Ideas de encadenamiento

| Idea | Paso 1 | Paso 2 | Paso 3 |
|---|---|---|---|
| Traducir, resumir, formatear | Traduce el texto al español. | Extrae 2–3 ideas principales. | Lista de viñetas markdown. |
| Clasificar, redactar, revisar | Clasifica un mensaje de soporte por tema. | Redacta una respuesta según la clasificación. | Revisa el tono antes de entregarla. |
| Generar, criticar, mejorar | Genera un borrador a partir de una idea. | Critica sus debilidades. | Lo reescribe incorporando la crítica. |

Lo que hace válida una chain no es el tema: es que **cada paso tenga una responsabilidad propia** y que el encadenamiento **aporte algo que un solo paso no lograría**.

El curso trae un ejemplo completo de la primera idea. Fíjate que ahí se encadenan los **pasos ya armados** (`paso_traducir | lambda | paso_resumir | ...`) en vez de repetir `plantilla | modelo | StrOutputParser()`; las dos formas son equivalentes:

```python
cadena_ejemplo = (
    paso_traducir
    | (lambda traduccion: {"traduccion": traduccion})
    | paso_resumir
    | (lambda ideas: {"ideas": ideas})
    | paso_formato
)
```

### Cómo depurar

1. Corre cada paso por separado con `.invoke()` y confirma con `print(type(...))` que devuelve `str`.
2. Revisa que los nombres coincidan: si la plantilla espera `{clasificacion}` y la lambda arma `{"tipo": ...}`, hay `KeyError`.
3. Pon un `print()` temporal después de cada paso mientras desarrollas, y quítalo antes de entregar.

### Cómo se prueba (sin gastar tokens)

Igual que con el cliente del Módulo 2, la prueba **mockea el modelo**:

```python
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage

from cadena_tres_pasos import construir_cadena


def test_cadena_conecta_los_tres_pasos():
    modelo_falso = MagicMock()
    modelo_falso.side_effect = [
        AIMessage(content="punto 1\npunto 2\npunto 3"),
        AIMessage(content="texto simplificado"),
        AIMessage(content="- viñeta 1\n- viñeta 2"),
    ]
    cadena = construir_cadena(modelo_falso)
    resultado = cadena.invoke({"texto": "texto de prueba"})
    assert modelo_falso.call_count == 3
    assert "viñeta" in resultado
```

- **`side_effect` con una lista** hace que el mock devuelva un valor distinto en cada llamada, en orden: extracción, simplificación, formato.
- **El `side_effect` va en `modelo_falso`, no en `modelo_falso.invoke`.** Al componer un objeto suelto con `|`, LangChain lo envuelve y lo llama como `modelo_falso(...)`. Si configuras solo `.invoke.side_effect`, la prueba falla.
- **Cada valor tiene que ser un `AIMessage` real**, no un `MagicMock(content=...)`: `StrOutputParser` necesita un mensaje de verdad para extraer el texto.
- `call_count == 3` comprueba que realmente hubo tres pasos.

> El curso no muestra el `import` de `construir_cadena` en la prueba; lo agregué arriba porque sin él la prueba no corre.

### Errores frecuentes (actividad)

| Error | Por qué está mal |
|---|---|
| Nombres de variable que no coinciden entre pasos | La lambda arma `{"tipo": ...}` pero la plantilla espera `{clasificacion}` → `KeyError`. |
| Olvidar `StrOutputParser` en un paso intermedio | El siguiente paso recibe un objeto en vez de texto, y pega "texto basura" en el prompt. |
| Tres pasos que no dependen uno del otro | Si el paso 2 ignora la salida del paso 1, son tres llamadas independientes disfrazadas de chain. |
| Crear el modelo dentro de `construir_cadena` | Imposible reemplazarlo por un mock; recíbelo como parámetro. |

### Entrega

```bash
git add cadena_tres_pasos.py test_cadena_tres_pasos.py requirements.txt
git commit -m "agrega chain de tres pasos con LangChain"
git push
```

---

## 5. Cómo aplicarlo a este repositorio

Estado actual relevante:

- `requirements.txt` ya incluye `langchain`, `langchain-core`, `langchain-google-genai`, `python-dotenv` y `pytest`. No hace falta instalar nada.
- `.env` ya está en `.gitignore`.
- `src/cadena.py` existe pero **está vacío**: es el lugar natural para `construir_cadena(modelo)`.
- Las pruebas viven en `tests/` (`test_cliente.py`, `test_pipeline.py`), así que la prueba nueva iría en `tests/test_cadena.py`.
- El proyecto usa `gemini-3.5-flash` en `src/cliente.py` y `gemini-3.6-flash` en `src/consumir_gemini.py`. Elige uno para la chain y sé consistente; no copies el `gemini-3.8-flash` del curso sin revisarlo.

Idea de chain para el dominio del proyecto (Fonasa / RSH), con la plantilla "clasificar, redactar, revisar":

| Paso | Responsabilidad | `temperature` sugerida |
|---|---|---|
| 1. Clasificar | Identifica de qué trata la consulta del usuario: tramo Fonasa, RSH, beneficio u otro. | `0` |
| 2. Redactar | Escribe una respuesta según esa clasificación. | más alta |
| 3. Revisar | Revisa el tono y marca cualquier monto, porcentaje o tramo para verificarlo a mano. | `0` |

El paso 3 conecta con lo del Bloque 17: los montos y tramos son justamente los datos que `f1` no distingue, así que la chain debería señalarlos en vez de esconderlos.

Ojo con la cuota: cada `.invoke()` de la chain hace **tres** llamadas al modelo. Con el límite gratuito (unas 20 peticiones diarias por modelo), son unas 6 corridas completas por día. Haz la mayor parte del desarrollo con la prueba mockeada.

---

**Siguiente:** Bloque 19, enrutamiento condicional: que la chain elija un camino distinto según el tipo de entrada.
