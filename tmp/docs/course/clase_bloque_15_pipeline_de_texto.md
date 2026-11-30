# Bloque 15: pipeline de texto y métricas de evaluación de salidas

Clase del 25 de noviembre de 2026. Esta guía explica el Bloque 15 del curso (Módulo 2, primer bloque de la Unidad 2.2), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | De texto crudo a vector: limpieza, tokenización y más | [15644](https://learning-pro.skillnest.com/mod/page/view.php?id=15644) |
| 2 | Cuando la métrica engaña: construcción en vivo del pipeline | [15645](https://learning-pro.skillnest.com/mod/page/view.php?id=15645) |
| 3 | Construye tu pipeline de procesamiento de texto [Actividad práctica] | [15646](https://learning-pro.skillnest.com/mod/page/view.php?id=15646) |

**Este bloque tiene entrega:** `pipeline_texto.py` y su archivo de pruebas, con su commit.

**Ningún ejemplo necesita la API**, salvo la actividad.

---

## 1. El panorama general

Con el cliente terminado ya puedes generar texto todas las veces que quieras. Esta unidad no agrega otra forma de generar: enseña a **medir qué tan buena es la salida**. Y eso empieza antes de cualquier métrica, dejando el texto en un formato comparable.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Normalizar, partir en palabras y contar | `re.sub`, `split`, `collections.Counter` ("bolsa de palabras") |
| 2 | Ver cómo una métrica se equivoca sin normalizar, y juntar los pasos | `procesar_texto`; los límites de orden y de repeticiones |
| 3 | Actividad: el pipeline en el proyecto propio, sobre salidas reales | Comparación antes/después y dos pruebas con `pytest` |

---

## 2. Lección 1: de texto crudo a vector

### Por qué el texto crudo no sirve para medir

"Hola, Mundo!" y "hola mundo" dicen lo mismo, pero son cadenas distintas. Una métrica aplicada sin normalizar **penaliza el formato, no el contenido**, y todas las métricas de la unidad heredan ese ruido.

### Limpieza

```python
import re


def limpiar_texto(texto: str) -> str:
    """Normaliza el texto: minúsculas y sin puntuación."""
    texto = texto.lower()
    texto = re.sub(r"[^\w\s]", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto
```

- **`[^\w\s]`**: todo lo que no sea letra, número o espacio (la puntuación) se reemplaza por nada.
- **`\s+` → `" "`**: varios espacios seguidos quedan en uno; `strip()` quita los de los extremos.
- En Python 3, `\w` reconoce las tildes y la ñ: no se pierden letras del español.

### Tokenización

```python
def tokenizar(texto_limpio: str) -> list[str]:
    """Convierte texto limpio en una lista de tokens."""
    return texto_limpio.split()
```

Es simple a propósito. NLTK o spaCy tokenizan mejor (abreviaturas, contracciones), pero para esta unidad basta separar por espacios un texto ya limpio, y no agrega dependencias.

### Tres casos que conviene conocer

| Caso | Qué pasa |
|---|---|
| Números | **Sobreviven**: `\w` incluye dígitos ("tiene 3 gatos" queda igual) |
| Emojis y símbolos | **Desaparecen**, igual que la puntuación |
| Texto que era solo puntuación | Queda **lista vacía**: `procesar_texto("¡¡¡...!!!")` → `[]`. Si después divides por la cantidad de tokens, ojo con la división por cero |

No son errores: son decisiones que el pipeline ya está tomando, aunque no las hayas escrito.

### De tokens a un vector: contar

```python
from collections import Counter


def vectorizar(tokens: list[str]) -> Counter:
    """Cuenta cuántas veces aparece cada token."""
    return Counter(tokens)
```

`['el', 'gato', 'y', 'el', 'perro']` queda `{'el': 2, 'gato': 1, 'y': 1, 'perro': 1}`. Es la **bolsa de palabras** ("bag of words"): la forma más simple de convertir texto en números. El Bloque 16 la usa para una métrica formal.

### Y más (que no se construye todavía)

- **Stopwords**: quitar palabras vacías ("el", "la", "de").
- **Lematización o stemming**: "corriendo" y "corrió" → "correr".

No se agregan: **sobrenormalizar puede ocultar diferencias que sí importan**.

### Script completo: `pipeline_limpieza.py`

La versión final agrega una validación de tipo, para fallar con un mensaje claro en vez de un `AttributeError` críptico:

```python
import re

from collections import Counter


def limpiar_texto(texto: str) -> str:
    """Normaliza el texto: minúsculas y sin puntuación."""
    if not isinstance(texto, str):
        tipo = type(texto).__name__
        raise TypeError(f"limpiar_texto espera str, no {tipo}")

    texto = texto.lower()
    texto = re.sub(r"[^\w\s]", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def tokenizar(texto_limpio: str) -> list[str]:
    """Convierte texto limpio en una lista de tokens."""
    return texto_limpio.split()


def vectorizar(tokens: list[str]) -> Counter:
    """Cuenta cuántas veces aparece cada token."""
    return Counter(tokens)


if __name__ == "__main__":
    texto = "El gato, el perro y el gato corren."
    texto_limpio = limpiar_texto(texto)
    tokens = tokenizar(texto_limpio)
    conteo = vectorizar(tokens)
    print("Texto limpio:", texto_limpio)
    print("Tokens:", tokens)
    print("Conteo:", conteo)
```

```text
Texto limpio: el gato el perro y el gato corren
Tokens: ['el', 'gato', 'el', 'perro', 'y', 'el', 'gato', 'corren']
Conteo: Counter({'el': 3, 'gato': 2, 'perro': 1, 'y': 1, 'corren': 1})
```

### Problemas frecuentes

- **`AttributeError` con algo que no es texto** (`None`, un número): la versión completa lanza `TypeError` claro.
- **Tildes corruptas al leer un archivo**: abrirlo siempre con `encoding="utf-8"`.
- **Pasar la respuesta completa de la API**: `consultar_modelo` ya devuelve un `str`; si le pasas el diccionario de respuesta, sale el `TypeError`.
- **División por cero con listas vacías**: comprobar antes de dividir por `len(tokens)`.

---

## 3. Lección 2: cuando la métrica engaña

### El problema

La métrica: **qué proporción de las palabras de la referencia aparece en la respuesta**.

```python
referencia = "El cielo es azul."
respuesta = "el cielo es azul"

tokens_referencia = referencia.split()
tokens_respuesta = respuesta.split()

comunes = set(tokens_referencia) & set(tokens_respuesta)

if tokens_referencia:
    proporcion = len(comunes) / len(set(tokens_referencia))
else:
    proporcion = 0.0

print(f"Coincidencia: {proporcion:.0%}")
```

```text
Coincidencia: 50%
```

Dicen lo mismo, pero "El" ≠ "el" y "azul." ≠ "azul". Solo "cielo" y "es" coinciden: 2 de 4. La métrica no está mal: mide exactamente lo que le diste.

- **`set(...) & set(...)`**: las palabras distintas que están en los dos lados.
- **`:.0%`**: formatea 0.5 como `50%`.

### El pipeline: una función para los dos pasos

```python
def procesar_texto(texto):
    texto_limpio = limpiar_texto(texto)
    return tokenizar(texto_limpio)
```

Juntarlos evita que alguien, en otra parte del código, se olvide de uno de los dos.

Con las mismas oraciones pasadas por `procesar_texto`, la coincidencia es **100%**. El pipeline corrigió una diferencia de formato artificial, no una de contenido.

### Límite 1: el orden

```python
referencia = "El perro persiguió al gato."
respuesta = "El gato persiguió al perro."
```

Pasadas por `procesar_texto`: **100%**. Dicen lo contrario, pero usan las mismas palabras, y un conjunto no sabe nada de orden. Ningún ajuste al pipeline lo arregla: es un límite del tipo de métrica. Ese caso se revisa con criterio propio (Bloque 17).

### Límite 2: las repeticiones

Con `set()`, "el gato el gato" y "el gato" son el mismo conjunto. `Counter` (`vectorizar`) sí distingue "aparece una vez" de "dos veces"; el Bloque 16 lo usa para una métrica que cuenta repeticiones.

### Problemas frecuentes

- **`NameError: name 'limpiar_texto'`**: falta correr el bloque de "estado previo" con las dos funciones.
- **`ZeroDivisionError`**: referencia vacía o solo puntuación; los bloques ya traen el `if tokens_referencia`.
- **Bloques fuera de orden**: sin el bloque que define `procesar_texto`, sale el mismo `NameError`.

---

## 4. Lección 3: la actividad

### Qué se construye

En `pipeline_texto.py`, en la misma carpeta que `cliente.py`:

```python
def limpiar_texto(texto: str) -> str: ...

def tokenizar(texto_limpio: str) -> list[str]: ...

def procesar_texto(texto: str) -> list[str]: ...
```

Más:

- **Al menos tres respuestas reales** generadas con `consultar_modelo`, comparadas contra una referencia escrita por ti, con la métrica de la lección 2.
- **Un registro del antes y el después** (impreso o en un archivo) para al menos uno de los tres casos: coincidencia sobre texto crudo y sobre texto procesado.

### Ejemplo del registro

```python
from cliente import consultar_modelo

from pipeline_texto import procesar_texto

consulta = "¿Qué es Python?"
referencia = "Python es un lenguaje de programación interpretado."
respuesta = consultar_modelo(consulta)

crudo_ref = referencia.split()
crudo_resp = respuesta.split()
comunes_crudo = set(crudo_ref) & set(crudo_resp)
pct_crudo = len(comunes_crudo) / len(set(crudo_ref))

tokens_ref = procesar_texto(referencia)
tokens_resp = procesar_texto(respuesta)
comunes = set(tokens_ref) & set(tokens_resp)
pct_proc = len(comunes) / len(set(tokens_ref))

print(f"[Caso 1] Coincidencia texto crudo: {pct_crudo:.1%}")
print(f"[Caso 1] Coincidencia texto procesado: {pct_proc:.1%}")
```

```text
[Caso 1] Coincidencia texto crudo: 57.1%
[Caso 1] Coincidencia texto procesado: 100.0%
```

Los números dependen de lo que responda el modelo. 57,1 % es 4 de las 7 palabras de la referencia.

### Cómo se prueba

Sin mocks, porque `procesar_texto` no toca la red:

```python
from pipeline_texto import procesar_texto


def test_procesar_texto_normaliza_mayusculas_y_puntuacion():
    resultado = procesar_texto("El Cielo, es AZUL!")

    assert resultado == ["el", "cielo", "es", "azul"]


def test_procesar_texto_solo_puntuacion_devuelve_lista_vacia():
    resultado = procesar_texto("¡¡¡...!!!")

    assert resultado == []
```

La segunda no es rebuscada: es lo que recibe tu código si una respuesta vino vacía o cortada.

### Entrega (como la pide el curso)

```bash
git add pipeline_texto.py test_pipeline_texto.py
git commit -m "agrega pipeline de limpieza y tokenización de texto"
git push
```

### Errores frecuentes

- **Procesar un solo lado** de la comparación: queda desalineada igual que en el ejemplo de la lección 2.
- **Confundir coincidencia perfecta con respuesta correcta**: el orden puede cambiar el sentido.
- **Limpiar de más en español**: quitar "¿" y "¡" es razonable aquí, pero conviene pensarlo en textos reales.

### Qué sigue

- **Repeticiones** → `Counter` en vez de `set()`: Bloque 16.
- **Significado y orden** → no se resuelven con más matemática; criterio cualitativo en el Bloque 17.
