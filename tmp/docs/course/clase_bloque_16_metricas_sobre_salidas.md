# Bloque 16: cálculo de métricas sobre las salidas del cliente propio

Clase del 25 de noviembre de 2026. Esta guía explica el Bloque 16 del curso (Módulo 2, Unidad 2.2), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Pon número a tus propias salidas generadas | [15647](https://learning-pro.skillnest.com/mod/page/view.php?id=15647) |
| 2 | Sus límites: por qué la métrica sola no basta | [15648](https://learning-pro.skillnest.com/mod/page/view.php?id=15648) |
| 3 | Métricas ya calculadas sobre las salidas de tu propio cliente | [15649](https://learning-pro.skillnest.com/mod/page/view.php?id=15649) |

**Este bloque no pide commit propio:** la lección 3 termina con un `resultados_metricas.json` guardado.

---

## 1. El panorama general

El Bloque 15 terminó con una métrica que usa `set()` y por eso trata igual "aparece una vez" y "aparece varias veces". Este bloque la reemplaza por una métrica formal, de las que se usan de verdad, y después muestra dónde se equivoca.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Precisión, cobertura y F1 contando repeticiones | `Counter & Counter`, `contar_coincidencias`, `calcular_precision_cobertura_f1` |
| 2 | Tres casos donde el número dice lo contrario de la verdad | Sinónimos, dato equivocado, negación |
| 3 | La métrica sobre varias salidas reales, guardada y ordenada | `calcular_metricas`, `json.dump`, `resumir_metricas`, peores casos primero |

---

## 2. Lección 1: precisión, cobertura y F1

### Dos preguntas en vez de una

- **Precisión:** de todo lo que **generó** el modelo, ¿cuánto está en la referencia?
- **Cobertura (recall):** de todo lo que **debía decir** la respuesta, ¿cuánto dijo?

Una respuesta corta y exacta tiene precisión alta y cobertura baja. Una larga y detallada, al revés. Es la misma distinción que se usa para evaluar clasificadores, y la base de métricas reales como ROUGE.

### Contar coincidencias sin perder las repeticiones

`Counter & Counter` no une conjuntos: para cada palabra toma **el mínimo** de veces entre los dos lados.

```python
from collections import Counter


def contar_coincidencias(
    tokens_referencia: list[str],
    tokens_respuesta: list[str],
) -> int:
    """Cuenta las coincidencias entre referencia y respuesta."""
    conteo_referencia = Counter(tokens_referencia)
    conteo_respuesta = Counter(tokens_respuesta)
    interseccion = conteo_referencia & conteo_respuesta
    return sum(interseccion.values())
```

Ahora "el gato el gato" contra "el gato" ya no da 100 %: la referencia tiene un solo "el" y un solo "gato", así que la intersección toma como máximo uno de cada uno.

### Las tres métricas

```python
def calcular_precision_cobertura_f1(
    tokens_referencia: list[str],
    tokens_respuesta: list[str],
) -> dict[str, float]:
    """Calcula precisión, cobertura y F1 de dos listas de tokens."""
    coincidencias = contar_coincidencias(
        tokens_referencia, tokens_respuesta
    )

    if not tokens_respuesta or not tokens_referencia:
        return {"precision": 0.0, "cobertura": 0.0, "f1": 0.0}

    precision = coincidencias / len(tokens_respuesta)
    cobertura = coincidencias / len(tokens_referencia)

    if precision + cobertura == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * cobertura / (precision + cobertura)

    resultado = {
        "precision": precision,
        "cobertura": cobertura,
        "f1": f1,
    }

    return resultado
```

- **Precisión** = coincidencias / tokens de la **respuesta**. **Cobertura** = coincidencias / tokens de la **referencia**.
- **F1** = 2 · P · C / (P + C): la media armónica, que baja mucho si una de las dos es baja.
- **El `if not ...` no es exagerado:** es el texto vacío del Bloque 15; sin él, la primera respuesta vacía da `ZeroDivisionError`.
- **El segundo `if`** evita dividir por cero cuando no hay ninguna coincidencia.

### Un ejemplo a mano

```text
referencia = "El gato duerme en el sofá."
respuesta  = "El gato duerme en el sillón todo el día."
```

| Paso | Referencia | Respuesta |
|---|---|---|
| Tokens | `el gato duerme en el sofá` (6) | `el gato duerme en el sillón todo el día` (9) |
| Conteo | `el:2, gato, duerme, en, sofá` | `el:3, gato, duerme, en, sillón, todo, día` |
| Intersección | `el:2` + `gato` + `duerme` + `en` = **5** | |

Precisión 5/9 ≈ **0.56**, cobertura 5/6 ≈ **0.83**, F1 ≈ **0.67**. Es el patrón de "respuesta más larga que la referencia": cobertura alta, precisión más baja.

### Qué número priorizar

- **Referencia corta y específica** (un valor exacto, un campo de formulario): **precisión**. Agregar de más es peor que quedarse corto.
- **Referencia larga y detallada** (un resumen con varios puntos): **cobertura**. Que falte un punto pesa más que unas palabras extra.
- **F1** solo sirve si no quieres elegir; muchas veces conviene mirar las dos por separado.

### Sobre una salida real

```python
referencia = procesar_texto(
    "Python es un lenguaje de programación interpretado."
)

respuesta = procesar_texto(consultar_modelo("¿Qué es Python?"))

resultado = calcular_precision_cobertura_f1(referencia, respuesta)

print(resultado)
```

```text
{'precision': 0.833, 'cobertura': 0.714, 'f1': 0.769}
```

El resultado depende de lo que responda el modelo.

### Problemas frecuentes

- **Falla de conexión o sin API key:** solo el último ejemplo la necesita; los demás se prueban con listas de tokens.
- **`consultar_modelo` devuelve vacío:** el `if not ...` devuelve 0.0 en las tres métricas.
- **Pasar un `str` en vez de una lista:** `Counter` cuenta **caracteres** y no falla; el resultado no tiene sentido. Siempre pasar la salida de `procesar_texto`.

---

## 3. Lección 2: por qué la métrica sola no basta

Los tres ejemplos usan texto fijo, sin API.

### Caso 1: el sinónimo perfecto (castiga lo que estaba bien)

```python
referencia = procesar_texto("El auto es veloz.")
respuesta = procesar_texto("El vehículo es rápido.")

resultado = calcular_precision_cobertura_f1(referencia, respuesta)
print(resultado)
```

```text
{'precision': 0.5, 'cobertura': 0.5, 'f1': 0.5}
```

Solo "el" y "es" coinciden. Dice lo mismo con otras palabras, y la métrica le pone la mitad. Es un límite de toda métrica de **coincidencia léxica** ("lexical overlap"); resolverlo requiere comparar significado.

### Caso 2: el dato equivocado (premia lo que estaba mal)

```python
referencia = procesar_texto("Python fue creado en 1991.")
respuesta = procesar_texto("Python fue creado en 1989.")
```

```text
{'precision': 0.8, 'cobertura': 0.8, 'f1': 0.8000000000000002}
```

4 de 5 tokens coinciden; solo cambia el año. **F1 0.8 para un dato falso.** El `0.8000000000000002` es ruido normal de punto flotante. Es especialmente riesgoso con **números, nombres propios y fechas**: un solo token que es un hecho verificable.

### Caso 3: la palabra que falta (el más engañoso)

```python
referencia = procesar_texto(
    "Python no es un lenguaje compilado."
)
respuesta = procesar_texto("Python es un lenguaje compilado.")
```

```text
{'precision': 1.0, 'cobertura': 0.8333333333333334, 'f1': 0.9090909090909091}
```

Los 5 tokens de la respuesta están en la referencia; falta solo "no". **F1 0.91 para una afirmación opuesta.** Agregar o quitar "no", "nunca" o "tampoco" casi no mueve el número.

### Qué te dice y qué no

| Sí te dice | No te dice |
|---|---|
| Qué tan parecidas son dos respuestas en la elección de palabras, de forma rápida y reproducible, sobre miles de respuestas | Si la respuesta es correcta, si se mantuvo el significado, si un dato concreto (fecha, nombre, cifra) está bien |

Útil para comparar en volumen y detectar desvíos grandes; **peligrosa como único criterio**.

### Para comprobar

Referencia: "El congreso aprobó la ley por 45 votos a favor." Respuesta: "El congreso no aprobó la ley por 45 votos a favor." ¿Qué límite aplica? **C, la palabra que sobra**: una sola negación invierte el sentido.

---

## 4. Lección 3: métricas sobre las salidas de tu cliente

### Una función de punta a punta

```python
def calcular_metricas(texto_referencia, texto_respuesta):
    tokens_referencia = procesar_texto(texto_referencia)
    tokens_respuesta = procesar_texto(texto_respuesta)
    return calcular_precision_cobertura_f1(
        tokens_referencia, tokens_respuesta
    )
```

No agrega lógica: garantiza que los dos lados pasen por `procesar_texto`, el olvido que mostró el Bloque 15.

### Varias consultas reales

```python
casos = [
    (
        "¿Qué es Python?",
        "Python es un lenguaje de programación interpretado.",
    ),
    ("¿Cuándo se creó Python?", "Python fue creado en 1991."),
    (
        "¿Qué es una lista en Python?",
        "Una lista es una colección ordenada y modificable.",
    ),
]

for consulta, referencia in casos:
    respuesta = consultar_modelo(consulta)
    metricas = calcular_metricas(referencia, respuesta)
    print(consulta, metricas)
```

Resultados de ejemplo del curso:

| Consulta | Precisión | Cobertura | F1 |
|---|---|---|---|
| ¿Qué es Python? | 0.83 | 0.71 | 0.77 |
| ¿Cuándo se creó Python? | 0.40 | 0.50 | 0.44 |
| ¿Qué es una lista en Python? | 0.62 | 0.62 | 0.62 |

Un F1 de 0.44 es un aviso para **leer**, no para descartar: puede ser un dato equivocado, una paráfrasis correcta o una respuesta más corta. **El número dice dónde mirar, no qué encontraste.**

### Guardar, no solo imprimir

```python
import json

resultados = []

for consulta, referencia in casos:
    respuesta = consultar_modelo(consulta)
    metricas = calcular_metricas(referencia, respuesta)
    resultados.append({
        "consulta": consulta,
        "respuesta": respuesta,
        **metricas,
    })

with open(
    "resultados_metricas.json", "w", encoding="utf-8"
) as archivo:
    json.dump(resultados, archivo, indent=2, ensure_ascii=False)
```

- **`**metricas`** desempaqueta el diccionario de métricas dentro del nuevo diccionario.
- **Se guarda la respuesta junto con los números**, para poder leer después los casos con F1 bajo sin regenerarlos.
- **`encoding="utf-8"` + `ensure_ascii=False`**: tildes legibles en el archivo; sin el `encoding`, en algunos sistemas falla o corrompe el texto.

### Resumir muchos resultados

```python
def resumir_metricas(resultados):
    if not resultados:
        return {
            "precision_promedio": 0,
            "cobertura_promedio": 0,
            "f1_promedio": 0,
        }

    n = len(resultados)

    return {
        "precision_promedio": sum(r["precision"] for r in resultados) / n,
        "cobertura_promedio": sum(r["cobertura"] for r in resultados) / n,
        "f1_promedio": sum(r["f1"] for r in resultados) / n,
    }
```

Con la tabla de arriba, el F1 promedio es cerca de **0.61**. Un promedio **esconde** si son tres respuestas mediocres o dos excelentes y una muy mala.

### Los peores casos primero

```python
peores_casos = sorted(resultados, key=lambda r: r["f1"])

for caso in peores_casos[:3]:
    print(caso["consulta"], caso["f1"])
```

```text
¿Cuándo se creó Python? 0.44
¿Qué es una lista en Python? 0.62
¿Qué es Python? 0.77
```

No reemplaza revisar todo, pero cambia el orden: primero los peores, no los primeros que se generaron.

### Problemas frecuentes

- **`NameError`** con `procesar_texto`, `calcular_metricas` o `consultar_modelo`: faltan las funciones de las lecciones anteriores en la sesión.
- **Tildes corruptas en el JSON:** falta `encoding="utf-8"`.
- **Falla de red o de cuota a mitad del ciclo:** se pierde lo ya calculado si solo se guarda al final; con muchas consultas, guardar dentro del ciclo.

### Qué sigue

Esto cierra la medición automática de la unidad. Lo que ningún número resuelve (leer con criterio, documentar dónde se equivocó la métrica) es el Bloque 17.
