# Bloque 19: enrutamiento condicional según el tipo de entrada

Clase del 3 de noviembre de 2026. Esta guía explica el Bloque 19 del curso (Módulo 2, Unidad 2.3), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Tu flujo, bifurcado: enrutamiento según la entrada | [15656](https://learning-pro.skillnest.com/mod/page/view.php?id=15656) |
| 2 | Cómo probar ambas rutas de un flujo condicional | [15657](https://learning-pro.skillnest.com/mod/page/view.php?id=15657) |
| 3 | Enrutamiento condicional, ya incorporado a tu chain | [15658](https://learning-pro.skillnest.com/mod/page/view.php?id=15658) |

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

La chain del Bloque 18 hace **siempre los mismos tres pasos**, sin importar la entrada. Muchos flujos reales necesitan otra cosa: que **el camino dependa del tipo de entrada**.

El ejemplo de la clase es un flujo de soporte. Una pregunta técnica, una queja y una sugerencia necesitan un tratamiento distinto: un prompt distinto para cada una y, en un caso real, hasta un equipo humano distinto al final.

La solución tiene dos partes:

1. **Un paso de clasificación** que decide de qué tipo es la entrada.
2. **Una bifurcación** (`RunnableBranch`) que elige la ruta según esa clasificación.

```
{"mensaje": "La app se cierra cada vez que subo una foto."}
   │
   ├─ RunnablePassthrough.assign(categoria=paso_clasificacion)
   │     └─ plantilla | modelo | StrOutputParser() | strip().lower()  → "queja"
   │
   │  {"mensaje": "...", "categoria": "queja"}
   │
   └─ RunnableBranch
         ├─ categoria == "queja"       → cadena_queja        ✔ (se detiene aquí)
         ├─ categoria == "sugerencia"  → cadena_sugerencia
         └─ (por defecto)              → cadena_pregunta
```

No hay que instalar nada nuevo: `RunnableBranch` y `RunnablePassthrough` vienen en `langchain-core`, la misma librería de `PromptTemplate` y `StrOutputParser`.

---

## 2. Lección 1: el flujo bifurcado

### El paso de clasificación

Su estructura es igual a cualquier paso del Bloque 18: plantilla, modelo y parser. Lo que cambia es **cómo se usa su salida**: no es el resultado final, sino la señal para elegir el camino.

```python
plantilla_clasificacion = PromptTemplate.from_template(
    "Clasifica el siguiente mensaje de soporte en una sola "
    "palabra: pregunta, queja o sugerencia. Responde solo "
    "con esa palabra.\n\n{mensaje}"
)

paso_clasificacion = (
    plantilla_clasificacion
    | modelo
    | StrOutputParser()
    | (lambda texto: texto.strip().lower())
)
```

### Por qué normalizar con `.strip().lower()`

Aunque el prompt pida "una sola palabra en minúsculas", el modelo puede devolver `"Queja"`, `"queja."` o `"Queja \n"`. Si comparas ese texto con `== "queja"`, la comparación falla **sin avisar**.

- `.strip()` quita los espacios y saltos de línea del principio y del final.
- `.lower()` convierte todo a minúsculas.

Es el mismo patrón de la `lambda` del Bloque 18, pero aquí no arma un diccionario: solo limpia el texto.

> Ojo: `.strip()` no quita el punto final. Si el modelo responde `"queja."`, la comparación sigue fallando y el mensaje cae en la ruta por defecto. Si te pasa, agrega `.strip(".")` o compara con `in`.

### Las tres rutas

Cada categoría tiene **su propio prompt**, adaptado a lo que ese tipo de mensaje necesita:

| Ruta | Prompt |
|---|---|
| `cadena_pregunta` | "Responde esta pregunta técnica con precisión" |
| `cadena_queja` | "Responde con empatía, reconociendo el problema antes de ofrecer una solución" |
| `cadena_sugerencia` | "Agradece esta sugerencia y explica cómo se evaluará" |

Cada una se arma igual: `PromptTemplate.from_template(...) | modelo | StrOutputParser()`.

### `RunnableBranch`: elegir la ruta

```python
from langchain_core.runnables import RunnableBranch, RunnablePassthrough

bifurcacion = RunnableBranch(
    (lambda x: x["categoria"] == "queja", cadena_queja),
    (lambda x: x["categoria"] == "sugerencia", cadena_sugerencia),
    cadena_pregunta,
)
```

- Recibe pares `(condición, ruta)` y un último elemento **sin condición**, que es la **ruta por defecto**.
- Evalúa las condiciones **de arriba hacia abajo** y ejecuta la **primera** que sea verdadera. Las siguientes ya no se evalúan.
- Si ninguna es verdadera, ejecuta la ruta por defecto.

Cada condición es una `lambda` que recibe el diccionario de entrada (`x`) y devuelve `True` o `False`.

### `RunnablePassthrough.assign`: agregar una clave sin perder las demás

`bifurcacion` necesita dos cosas: la `categoria` para decidir y el `mensaje` original, porque cada ruta lo usa en su prompt.

```python
cadena_con_enrutamiento = (
    RunnablePassthrough.assign(categoria=paso_clasificacion)
    | bifurcacion
)

resultado = cadena_con_enrutamiento.invoke(
    {"mensaje": "La app se cierra cada vez que subo una foto."}
)
```

`RunnablePassthrough.assign(categoria=...)` corre `paso_clasificacion` sobre la entrada y devuelve **el mismo diccionario con una clave nueva**:

```python
{"mensaje": "La app se cierra..."}                         # entra
{"mensaje": "La app se cierra...", "categoria": "queja"}   # sale
```

**Diferencia con el Bloque 18:** allí la `lambda` armaba un diccionario nuevo (`{"puntos": puntos}`) y el valor anterior se perdía. Aquí se necesita conservar el `mensaje`, por eso se usa `assign`.

### El caso, paso a paso

| Paso | Qué pasa | Valor |
|---|---|---|
| 1 | Entrada | `{"mensaje": "La app se cierra..."}` |
| 2 | `assign` corre la clasificación y la normaliza | `"queja"` |
| 3 | El diccionario crece | `{"mensaje": "...", "categoria": "queja"}` |
| 4 | `bifurcacion` prueba `== "queja"`: verdadero | Elige `cadena_queja` |
| 5 | `cadena_queja` usa `{mensaje}` en su prompt | Respuesta empática (resultado final) |

Si no puedes decir qué valor tiene cada variable en algún paso, agrega un `print()` ahí mientras desarrollas.

### Errores típicos

| Síntoma | Causa | Solución |
|---|---|---|
| Un mensaje cae en la ruta equivocada, sin error | El modelo devolvió algo que ninguna condición reconoce (por ejemplo, "no estoy seguro"), y cae en la ruta por defecto en silencio | Corre `paso_clasificacion.invoke({"mensaje": ...})` por separado para ver qué devolvió |
| `AttributeError: 'dict' object has no attribute 'categoria'` | Escribiste `x.categoria` en la `lambda` | Los diccionarios se leen con corchetes: `x["categoria"]` |
| Error de autenticación | La llave no se cargó | `load_dotenv()` debe correr antes de crear `modelo` |

---

## 3. Lección 2: cómo probar cada ruta

### El problema

Si dejas que el modelo real clasifique durante la prueba, **la prueba no controla qué ruta se ejecuta**. Si el modelo clasifica distinto un día, la prueba ejercita otra ruta. Es el mismo principio que viste con `test_cliente.py`: una prueba que depende de la API real no es confiable.

Con una bifurcación hay que falsear **dos cosas**: la clasificación (para forzar la ruta) y la ruta (para no llamar al modelo).

### Refactor previo: funciones que reciben sus piezas

Para poder reemplazar piezas por mocks, el código se envuelve en funciones que las reciben como parámetros, igual que `construir_cadena` en la práctica del Bloque 18:

```python
def construir_paso_clasificacion(modelo):
    return (
        plantilla_clasificacion
        | modelo
        | StrOutputParser()
        | (lambda texto: texto.strip().lower())
    )


def construir_cadena_con_enrutamiento(
    paso_clasificacion,
    cadena_queja=None,
    cadena_sugerencia=None,
    cadena_pregunta=None,
):
    cadena_queja = cadena_queja or RunnablePassthrough()
    cadena_sugerencia = cadena_sugerencia or RunnablePassthrough()
    cadena_pregunta = cadena_pregunta or RunnablePassthrough()
    bifurcacion = RunnableBranch(
        (lambda x: x["categoria"] == "queja", cadena_queja),
        (lambda x: x["categoria"] == "sugerencia", cadena_sugerencia),
        cadena_pregunta,
    )
    return RunnablePassthrough.assign(categoria=paso_clasificacion) | bifurcacion
```

`cadena_queja or RunnablePassthrough()` significa: "si no me pasaron esta ruta, usa una que deja pasar la entrada tal cual". Así, en cada prueba basta con pasar **la ruta que quieres verificar**.

### Forzar una ruta con un mock

```python
from unittest.mock import MagicMock

from langchain_core.messages import AIMessage

from enrutamiento import construir_cadena_con_enrutamiento, construir_paso_clasificacion


def test_enrutamiento_va_a_cadena_queja():
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.return_value = "queja"
    cadena_queja_falsa = MagicMock()
    cadena_queja_falsa.return_value = "respuesta de queja"

    cadena = construir_cadena_con_enrutamiento(
        paso_clasificacion=clasificacion_falsa,
        cadena_queja=cadena_queja_falsa,
    )
    resultado = cadena.invoke({"mensaje": "esto no funciona nunca"})

    assert cadena_queja_falsa.called
    assert resultado == "respuesta de queja"
```

- Se mockea **`paso_clasificacion` completo**, no el modelo. Así controlas la categoría directamente.
- **`.return_value` y no `.invoke.return_value`.** Cuando un `MagicMock` va dentro de una chain (con `|`, `RunnableBranch` o `assign`), LangChain lo llama como una función común (`clasificacion_falsa(...)`), no con `.invoke()`. Si configuras `.invoke.return_value`, no da error, pero el mock nunca lo usa.
- `assert cadena_queja_falsa.called` comprueba que esa ruta se ejecutó.

### Probar la normalización por separado

```python
def test_clasificacion_normaliza_antes_de_comparar():
    modelo_falso = MagicMock()
    modelo_falso.return_value = AIMessage(content=" Queja \n")

    resultado = construir_paso_clasificacion(modelo_falso).invoke({"mensaje": "algo salió mal"})

    assert resultado == "queja"
```

- Aquí el mock devuelve un **`AIMessage` real**, no un `MagicMock(content=...)`. `StrOutputParser` necesita un mensaje genuino para leer su `.content`.
- Esta prueba no verifica el enrutamiento, sino **un paso intermedio**. Sin ella, si alguien borra el `.strip().lower()`, solo lo notarías por casualidad.

### Probar la ruta por defecto

Es la más fácil de olvidar, porque no tiene una condición que te recuerde que existe. Pero es la que se ejecuta ante **cualquier categoría que no anticipaste**:

```python
def test_enrutamiento_usa_default_ante_categoria_desconocida():
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.return_value = "categoria_inventada"
    cadena_pregunta_falsa = MagicMock()
    cadena_pregunta_falsa.return_value = "respuesta por defecto"

    cadena = construir_cadena_con_enrutamiento(
        paso_clasificacion=clasificacion_falsa,
        cadena_pregunta=cadena_pregunta_falsa,
    )
    cadena.invoke({"mensaje": "mensaje ambiguo"})

    assert cadena_pregunta_falsa.called
```

### Cuántas pruebas bastan

El piso razonable para cualquier bifurcación:

1. **Una prueba por cada condición explícita** (aquí: `queja` y `sugerencia`).
2. **Una prueba para la ruta por defecto**, con una categoría inventada.
3. **Una prueba para cada transformación** entre la clasificación y la comparación (aquí: la normalización).

Varias pruebas cortas valen más que una larga: si una falla, sabes exactamente qué ruta se rompió.

```bash
pytest test_enrutamiento.py
# test_enrutamiento.py ....    [100%]
# 4 passed in 0.19s
```

### Errores típicos

| Síntoma | Causa |
|---|---|
| `NameError: name 'MagicMock' is not defined` | Falta el import al inicio del archivo de pruebas |
| La prueba falla o pasa por una razón distinta | Configuraste `.invoke.return_value` en vez de `.return_value` |
| Escribiste `retrun_value` y no hubo error | Un `MagicMock` común crea cualquier atributo que le pidas. Con `MagicMock(spec=AIMessage)`, un atributo que no existe en la clase sí lanza `AttributeError` |

---

## 4. Lección 3: el archivo consolidado

La lección junta todo en `enrutamiento.py`, organizado en **tres bloques** con una responsabilidad cada uno:

| Bloque | Contenido |
|---|---|
| 1. Clasificación | `plantilla_clasificacion` y `paso_clasificacion` (con la normalización) |
| 2. Rutas | `cadena_pregunta`, `cadena_queja`, `cadena_sugerencia` |
| 3. Bifurcación | `bifurcacion` y `cadena_con_enrutamiento` |

El archivo termina invocando la chain con un mensaje de cada tipo, para ver las tres rutas funcionando.

### Qué cambió desde el Bloque 18

1. **Un paso de clasificación nuevo.** En el Bloque 18 todos los pasos se ejecutaban siempre, sin decidir nada.
2. **`RunnablePassthrough.assign` en vez de una `lambda` que arma un diccionario nuevo**, para conservar el `mensaje` y agregar la `categoria`.
3. **Tres rutas de destino en vez de un camino fijo**, cada una con su propio prompt.

### Ejercicio mental: agregar una cuarta categoría

Para agregar `elogio` (un mensaje que solo felicita):

1. **Prompt de clasificación:** agregar `elogio` a la lista de categorías.
2. **Bloque 2:** una `cadena_elogio` con su propio prompt (agradecer sin ofrecer una solución que nadie pidió).
3. **Bloque 3:** una condición nueva en `RunnableBranch`, **antes** de la ruta por defecto.
4. **Pruebas:** una prueba que fuerce `categoria = "elogio"`.

Ninguno de estos cambios toca las rutas existentes. Ese es el beneficio de separar en bloques.

### Depurar qué le llega a la bifurcación

```python
RunnablePassthrough.assign(categoria=paso_clasificacion).invoke({"mensaje": tu_mensaje})
# → {"mensaje": "...", "categoria": "..."}
```

Corre solo la primera mitad de la chain y te muestra el diccionario exacto que recibe `bifurcacion`.

### Checklist de cierre

- [ ] ¿La clasificación devuelve siempre una categoría esperada, probando a mano con varios mensajes?
- [ ] ¿Cada ruta (las condicionales y la por defecto) tiene su propia prueba, con la clasificación mockeada?
- [ ] ¿Cada ruta usa un prompt realmente distinto, y no la misma plantilla con otro nombre?

---

## 5. Inconsistencias del material

- **La prueba de "pregunta" no prueba una condición.** `pregunta` no tiene condición en `RunnableBranch`: es la ruta por defecto. `test_enrutamiento_va_a_cadena_pregunta` termina probando lo mismo que la prueba de la ruta por defecto.
- **Falta la prueba de `sugerencia`.** El material dice que hay que probar cada condición explícita (`queja` y `sugerencia`), pero ninguna de las cuatro pruebas fuerza `sugerencia`. Conviene agregarla.
- **El nombre del modelo cambia:** `gemini-3.8-flash` en las lecciones 1 y 3, y `gemini-2.0-flash` en el script completo de la lección 1. Usa el modelo de tu decisión de arquitectura.
- **La variable de la llave:** el material habla de `GEMINI_API_KEY`, pero este proyecto usa `API_KEY` y se la pasa explícitamente al modelo (`ChatGoogleGenerativeAI(..., api_key=API_KEY)`), como en `src/cadena.py`. Mantén ese patrón.

---

## 6. Cómo aplicarlo a este repositorio

### En `main` (ejercicio del curso)

1. Crear `src/enrutamiento.py` con las funciones `construir_paso_clasificacion` y `construir_cadena_con_enrutamiento`, creando el `modelo` igual que en `src/cadena.py`.
2. Crear `tests/test_enrutamiento.py` con **cinco pruebas**: `queja`, `sugerencia`, ruta por defecto, normalización y, si quieres conservarla, la de `pregunta` del material.
3. El código que llama a la API real debe ir dentro de `if __name__ == "__main__":`, para que importar el módulo en las pruebas no gaste cuota.

### En `proyecto_final` (la aplicación)

Este bloque calza directamente con el prompt `ENRUTADOR` que ya existe en `app/prompts.py` (marcado "aún sin uso"). Sus intenciones son las rutas:

| Intención (`ENRUTADOR`) | Ruta | Qué hace hoy / después |
|---|---|---|
| `BUSQUEDA_RAG_NORMATIVA` | `orientar()` | Hoy responde con el prompt `ORIENTACION`; con el RAG (Bloques 24–28), buscará en `normativa/` |
| `GENERAR_REPORTE` | Reporte para la oficina | Trabajo futuro (ver `docs/diseno_funcional.md`) |
| `CONVERSACIONAL` (por defecto) | Respuesta breve | Saludos, agradecimientos y temas fuera de alcance |

Dos decisiones de diseño a favor de la aplicación:

- **La ruta por defecto debe ser la más segura.** En el ejemplo del curso es `cadena_pregunta`; en la aplicación conviene que sea `CONVERSACIONAL`, con un prompt que **no** entregue información normativa. Así, una clasificación rara nunca termina en una respuesta sobre beneficios inventada.
- **Clasificar con JSON en vez de texto libre.** `ENRUTADOR` ya usa `response_schema` con un `enum` para `intent`, así que Gemini solo puede devolver una de las tres intenciones. Eso evita el problema de `"queja."` o `"Queja \n"` desde el origen. La normalización sigue siendo útil como respaldo.

**Siguiente:** Bloque 20, que un paso que falle no tumbe todo el flujo.
