# Bloque 28: latencia y costo del flujo RAG completo

Clase del 17 de noviembre de 2026. Esta guía explica el Bloque 28 del curso (Módulo 2, "Latencia y costo del flujo RAG completo"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Lo que cuesta un RAG completo: latencia y costo real | [20432](https://learning-pro.skillnest.com/mod/page/view.php?id=20432) |
| 2 | Checklist del flujo RAG: qué se revisa | [20433](https://learning-pro.skillnest.com/mod/page/view.php?id=20433) |
| 3 | Registra la latencia y el costo de tu flujo RAG [Actividad core] | [20434](https://learning-pro.skillnest.com/mod/page/view.php?id=20434) |

**Este bloque sí tiene entrega:** `registro_rag.py` y `registros_latencia_costo.jsonl`, con su commit. **Cierra la Unidad 2.5** y es el último dato antes del Gate 2. El siguiente es el Bloque 29, que abre la Unidad 2.6 (personalización de modelos).

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

Una consulta RAG no es una sola llamada a la API: son varias etapas encadenadas, cada una con su propia latencia, y al menos una con su propio costo en tokens.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Dónde se va el tiempo y el dinero | Context manager `medir`, factor de crecimiento del prompt, fórmula de costo |
| 2 | Checklist de todo el flujo | Revisión de los bloques 24 a 28 y un `preflight_check` sin API |
| 3 | Actividad: medición real | `registro_rag.py` con tiempos por etapa y `usage_metadata`, guardado en JSON Lines |

---

## 2. Lección 1: latencia y costo

La lección no necesita API key: la parte que se ejecuta usa `DeterministicFakeEmbedding` y un Chroma en memoria. Se instala con `pip install langchain-chroma`.

### Las tres etapas

| Etapa | Dónde corre | Peso habitual |
|---|---|---|
| **Embed de la pregunta** | Red | Una llamada de texto corto. La más rápida de las dos que van por red |
| **Búsqueda vectorial** | Local (Chroma) | La más rápida de las tres, por lejos |
| **Generación** | Red | Casi siempre la más lenta: procesa el prompt completo con el contexto y genera token por token |

### Medir cada etapa por separado

Sin desglose, un RAG lento es una caja negra. Un context manager chico lo resuelve:

```python
import time
from contextlib import contextmanager

tiempos = {}


@contextmanager
def medir(etapa):
    inicio = time.perf_counter()
    yield
    tiempos[etapa] = time.perf_counter() - inicio
```

Se usa envolviendo cada etapa. Este bloque es el **patrón** sobre tu flujo real (las variables son las tuyas), no se ejecuta aislado:

```python
with medir("embed_query"):
    vector = embeddings.embed_query(pregunta)

with medir("busqueda_vectorial"):
    chunks = vectorstore.similarity_search(pregunta, k=3)

with medir("generacion"):
    respuesta = chat_model.invoke(prompt)

for etapa, segundos in tiempos.items():
    print(f"{etapa}: {segundos * 1000:.2f} ms")
print(f"total: {sum(tiempos.values()) * 1000:.2f} ms")
```

La simulación con componentes de prueba mide solo las dos etapas locales:

```python
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_chroma import Chroma

corpus = [
    "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente.",
    "Los errores de autenticacion nunca se reintentan: fallan de inmediato con un ValueError.",
    "El costo de cada llamada se calcula a partir de totalTokenCount y la tarifa vigente por cada 1000 tokens.",
]
pregunta = "Que hace el cliente si hay un TimeoutError?"

embeddings_fake = DeterministicFakeEmbedding(size=16)
vectorstore = Chroma.from_texts(corpus, embedding=embeddings_fake, collection_name="demo_costos")

tiempos.clear()

with medir("embed_query"):
    vector = embeddings_fake.embed_query(pregunta)

with medir("busqueda_vectorial"):
    chunks = vectorstore.similarity_search(pregunta, k=3)

for etapa, segundos in tiempos.items():
    print(f"{etapa}: {segundos * 1000:.2f} ms")
print(f"total medido: {sum(tiempos.values()) * 1000:.2f} ms")
```

```text
embed_query: 0.13 ms
busqueda_vectorial: 2.52 ms
total medido: 2.65 ms
```

Los milisegundos varían entre máquinas y corridas. En local dio `0.12 ms` y `9.92 ms`. Lo estable es el orden de magnitud: **si el RAG se siente lento, el cuello de botella está en `embed_query` o en `generacion`, no en la búsqueda.**

### El costo: no es la pregunta, es todo el contexto

El prompt con citas del Bloque 26 se paga en tokens de entrada **en cada consulta**, no una sola vez como la indexación:

```python
PROMPT_TEMPLATE = """Responde la pregunta usando SOLO el contexto de abajo. Cita la \
fuente de cada afirmacion con su numero entre corchetes, como [1]. Si el contexto no \
alcanza para responder, dilo explicitamente en vez de inventar.

Contexto:
{contexto}

Pregunta: {pregunta}

Respuesta:"""

contexto = "\n\n".join([
    "[1] El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente. Los errores",
    "[2] errores de autenticacion nunca se reintentan: fallan de inmediato con un ValueError.",
    "[3] El costo de cada llamada se calcula a partir de totalTokenCount y la tarifa vigente por",
])

prompt_con_rag = PROMPT_TEMPLATE.format(contexto=contexto, pregunta=pregunta)


def aprox_tokens(texto):
    """Aproximacion habitual para espanol/ingles: ~4 caracteres por token."""
    return len(texto) // 4
```

| | Caracteres | Tokens aprox. |
|---|---|---|
| Pregunta sola | 43 | 10 |
| Prompt RAG con 3 chunks | 567 | 141 |
| **Factor de crecimiento** | **13.2x** | |

### La fórmula de costo

```python
def calcular_costo(tokens_entrada, tokens_salida, tarifa_entrada_x1000, tarifa_salida_x1000):
    costo_entrada = (tokens_entrada / 1000) * tarifa_entrada_x1000
    costo_salida = (tokens_salida / 1000) * tarifa_salida_x1000
    return costo_entrada + costo_salida


# valores de ejemplo, NO tarifas reales vigentes: consulta la documentacion oficial
TARIFA_ENTRADA_X1000 = 0.0001
TARIFA_SALIDA_X1000 = 0.0004

tokens_salida_estimados = 60  # el largo de la respuesta no cambia por usar RAG o no
```

```text
costo sin RAG: $0.000025
costo con RAG: $0.000038
aumento: 1.52x
```

**El dato clave:** la entrada creció 13 veces, pero el costo total solo 1.52 veces. La salida pesa tanto o más que la entrada (su tarifa suele ser mayor) y no cambia al agregar contexto. **No juzgues el costo mirando solo cuánto creció el prompt: calcula siempre las dos partes.**

Las tarifas no se escriben de memoria: se consultan en la documentación vigente del proveedor.

### Problemas frecuentes

| Síntoma | Causa | Qué hacer |
|---|---|---|
| Costo por consulta muy alto | `k` grande: cada chunk suma tokens de entrada | Revisar `k`. Un `k=10` "por si acaso" cuesta más del triple que `k=3`, y el recall se aplana rápido (Bloque 27) |
| El total no coincide con la suma de etapas | Se midió con `time.time()` | Usar `time.perf_counter()`, que no depende de ajustes del reloj |
| Tokens aproximados distintos a los de la API | `len // 4` es solo una heurística | Para el costo real, usar el conteo que devuelve la API |
| `NameError: pregunta` (o `tiempos`, `contexto`) | Bloques pegados en otro orden | Pegarlos en orden en un solo archivo |
| `ModuleNotFoundError: langchain_chroma` | Falta instalar o el venv no está activo | `pip install langchain-chroma` |

---

## 3. Lección 2: checklist del flujo RAG

La misma revisión que conviene repetir cada vez que se cambia algo del flujo.

| Área | Qué revisar |
|---|---|
| **Indexación** (B24-25) | `chunk_size` elegido con evidencia sobre tu corpus · chunks íntegros (sin vacíos ni duplicados, total de caracteres consistente) antes de gastar embeddings · el mismo `persist_directory` en indexación y consulta (causa típica de `count() = 0`) · `vectorstore/` en `.gitignore` |
| **Recuperación** (B26) | Metadata `fuente` pasada al indexar, no después · `k` elegido probando casos reales · saber si el score es distancia o similitud (en Chroma es **distancia**: menor es mejor) |
| **Generación con citas** (B26) | El prompt pide citar con el número de cada chunk · el prompt dice qué hacer si el contexto no alcanza |
| **Evaluación** (B27) | Etiquetas puestas **antes** de correr el retriever · 8 a 15 casos de distintas zonas del corpus · última corrida guardada con fecha para comparar |
| **Costo y latencia** (B28) | Tiempo medido por etapa, no solo el total · costo calculado con tu `k` y tu `chunk_size` reales |

### Preflight sin API

Varios ítems se verifican con un script corto, sin gastar cuota:

```python
import os


def preflight_check(persist_directory, gitignore_path=".gitignore"):
    """Confirma, sin llamar a ninguna API, que lo basico del flujo esta en orden."""
    problemas = []

    if not os.path.isdir(persist_directory):
        problemas.append(f"{persist_directory} no existe: corriste la indexacion?")

    if os.path.exists(gitignore_path):
        with open(gitignore_path, encoding="utf-8") as archivo:
            contenido = archivo.read()
        nombre_carpeta = persist_directory.rstrip("/")
        if nombre_carpeta not in contenido:
            problemas.append(f"{persist_directory} no esta en {gitignore_path}")
    else:
        problemas.append(f"no existe {gitignore_path} en este proyecto")

    return problemas


if __name__ == "__main__":
    problemas = preflight_check("vectorstore/")
    if problemas:
        print("Preflight con problemas:")
        for problema in problemas:
            print(" -", problema)
    else:
        print("Preflight OK: la carpeta del indice existe y esta en .gitignore")
```

Se guarda como `preflight.py` y se corre desde la raíz. Salidas posibles:

```text
Preflight OK: la carpeta del indice existe y esta en .gitignore
```

```text
Preflight con problemas:
 - vectorstore/ no existe: corriste la indexacion?
 - no existe .gitignore en este proyecto
```

```text
Preflight con problemas:
 - vectorstore/ no esta en .gitignore
```

No reemplaza el checklist, pero atrapa gratis los errores de configuración antes de que parezcan un problema de calidad de recuperación.

---

## 4. Lección 3: la actividad

Instrumentar el flujo RAG real (embed, búsqueda, generación) con tiempo y tokens reales, y dejar un registro comparable. **Usa llamadas reales:** necesita `GEMINI_API_KEY` en `.env` y `pip install langchain-google-genai langchain-chroma python-dotenv`.

### El script

```python
import time
import json
from contextlib import contextmanager
from datetime import datetime, timezone

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

PROMPT_TEMPLATE = """Responde la pregunta usando SOLO el contexto de abajo. Cita la \
fuente de cada afirmacion con su numero entre corchetes, como [1]. Si el contexto no \
alcanza para responder, dilo explicitamente en vez de inventar.

Contexto:
{contexto}

Pregunta: {pregunta}

Respuesta:"""


def formatear_contexto(chunks_recuperados):
    lineas = []
    for i, doc in enumerate(chunks_recuperados, start=1):
        lineas.append(f"[{i}] {doc.page_content}")
    return "\n\n".join(lineas)


@contextmanager
def medir(tiempos, etapa):
    inicio = time.perf_counter()
    yield
    tiempos[etapa] = time.perf_counter() - inicio


def registrar_consulta(pregunta, persist_directory, k=3):
    """Corre una consulta RAG real, midiendo tiempo por etapa y tokens reales
    de la respuesta del modelo."""
    tiempos = {}

    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
    chat_model = ChatGoogleGenerativeAI(model="gemini-2.0-flash")

    with medir(tiempos, "embed_y_busqueda"):
        vectorstore = Chroma(persist_directory=persist_directory, embedding_function=embeddings)
        retriever = vectorstore.as_retriever(search_kwargs={"k": k})
        chunks = retriever.invoke(pregunta)

    contexto = formatear_contexto(chunks)
    prompt = PROMPT_TEMPLATE.format(contexto=contexto, pregunta=pregunta)

    with medir(tiempos, "generacion"):
        respuesta = chat_model.invoke(prompt)

    registro = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pregunta": pregunta,
        "k": k,
        "tiempos_ms": {etapa: round(s * 1000, 2) for etapa, s in tiempos.items()},
        "tiempo_total_ms": round(sum(tiempos.values()) * 1000, 2),
        "tokens": dict(respuesta.usage_metadata) if respuesta.usage_metadata else None,
    }
    return registro


if __name__ == "__main__":
    registro = registrar_consulta("tu pregunta de prueba aqui", persist_directory="vectorstore/")
    print(json.dumps(registro, indent=2, ensure_ascii=False))

    with open("registros_latencia_costo.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
```

**`respuesta.usage_metadata`** es un campo estándar de LangChain (no exclusivo de Gemini) con `input_tokens`, `output_tokens` y `total_tokens` de la llamada real. Son los números correctos para el costo, no la aproximación por caracteres de la lección 1.

### El registro

Ejemplo ilustrativo de la consola (los valores cambian; la estructura no):

```json
{
  "timestamp": "2026-10-05T15:30:50.295018+00:00",
  "pregunta": "que hace el cliente si hay un TimeoutError",
  "k": 3,
  "tiempos_ms": {
    "embed_y_busqueda": 17.06,
    "generacion": 850.27
  },
  "tiempo_total_ms": 867.33,
  "tokens": {
    "input_tokens": 150,
    "output_tokens": 38,
    "total_tokens": 188
  }
}
```

| Clave | Significado |
|---|---|
| `timestamp` | Momento de la corrida, en UTC |
| `k` | Chunks recuperados |
| `tiempos_ms` | Milisegundos por etapa |
| `tiempo_total_ms` | Suma de las etapas |
| `tokens` | Tokens reales de entrada, salida y total. `null` si esa consulta no devolvió datos de uso |

### El archivo JSON Lines

`registros_latencia_costo.jsonl` se abre con `"a"`: **crece una línea por corrida**, cada una un objeto JSON independiente (no una lista):

```text
{"timestamp": "...", "pregunta": "que hace el cliente si hay un TimeoutError", "k": 3, ..., "tokens": {"input_tokens": 150, "output_tokens": 38, "total_tokens": 188}}
{"timestamp": "...", "pregunta": "que hace el cliente si hay un TimeoutError", "k": 6, ..., "tokens": {"input_tokens": 222, "output_tokens": 38, "total_tokens": 260}}
```

Para leer el historial, `leer_registros.py`:

```python
import json

with open("registros_latencia_costo.jsonl", encoding="utf-8") as f:
    for linea in f:
        r = json.loads(linea)
        tokens_entrada = r["tokens"]["input_tokens"] if r["tokens"] else None
        print(f"k={r['k']}  input_tokens={tokens_entrada}  total={r['tiempo_total_ms']} ms  {r['pregunta'][:35]}")
```

```text
k=3  input_tokens=150  total=867.33 ms  que hace el cliente si hay un Timeo
k=6  input_tokens=222  total=860.38 ms  que hace el cliente si hay un Timeo
```

Al subir `k`, lo que cambia directamente es `input_tokens`, es decir, el costo. El tiempo depende sobre todo de la generación y de la red.

### Propiedades que siempre deben cumplirse

- `input_tokens` **crece** al subir `k` (comprobarlo con la misma pregunta en `k=3` y `k=6`).
- `tiempo_total_ms` varía entre corridas, pero no en órdenes de magnitud. Una diferencia de 10x seguida con la misma pregunta indica un problema de conexión o del servicio.
- El `.jsonl` crece exactamente una línea por corrida.

### Si algo no sale como esperabas

- **`AttributeError` al acceder a `usage_metadata`:** algunos proveedores no lo devuelven en ciertas condiciones (respuestas cortadas por error). El script ya lo protege; un `null` es una señal real, no un bug.
- **`generacion` siempre mucho mayor que `embed_y_busqueda`:** es lo esperado. Si importa la latencia percibida, ahí es donde conviene optimizar.

### Cómo se prueba

1. Correr `registrar_consulta` con **al menos 3 preguntas** del conjunto del Bloque 27 y confirmar 3 líneas nuevas en el `.jsonl`, cada una con las seis claves.
2. Correr la **misma pregunta con `k=3` y `k=6`** y confirmar que `input_tokens` creció.
3. Confirmar a simple vista que `generacion` es siempre la etapa más lenta.

### Entrega

```bash
git add registro_rag.py registros_latencia_costo.jsonl
git commit -m "agrega instrumentación de latencia y costo del flujo RAG"
git push
```

### Errores frecuentes

| Error | Por qué importa |
|---|---|
| Medir el total con un cronómetro externo | Sin desglose no se sabe dónde está el cuello de botella |
| Reportar una sola consulta como costo representativo | Una corrida no es una muestra: varias preguntas de distinto largo y distinto `k` |
| Mezclar datos de prueba descartables con corridas reales en el `.jsonl` | Si el archivo es para comparar, cada línea debe ser una corrida real |

---

## 5. Inconsistencias del material

1. **Otra vez tabulaciones mezcladas con espacios.** Los bloques de `medir`, `preflight_check`, `registrar_consulta` y `leer_registros.py` se copian con indentación mixta y dan `TabError`. En esta guía están reindentados. Con la indentación corregida, la salida de la lección 1 coincide con la del curso (43/10, 567/141, 13.2x, 1.52x; comprobado en local).
2. **Otra vez sin `collection_name`.** `Chroma(persist_directory=..., embedding_function=...)` abre la colección por defecto `langchain`. Con una colección propia, la recuperación trae 0 chunks, el contexto queda vacío y el modelo responde "no alcanza". La latencia y los tokens se registran igual, así que el error pasa inadvertido.
3. **La lección 1 mide tres etapas y la actividad, dos.** La actividad junta embed y búsqueda en `embed_y_busqueda`, y además mete adentro la creación de `Chroma(...)` y del retriever. Ese número incluye abrir el índice desde disco, no solo la consulta. El checklist pide medir "embed, búsqueda, generación" por separado.
4. **El modelo `gemini-2.0-flash` está escrito en el código.** Conviene usar el mismo modelo que ya usa el resto del proyecto, y revisar en la documentación vigente que siga disponible.
5. **`"a"` aquí y `"w"` en el Bloque 27.** Este bloque acumula corridas (lo correcto para comparar); el anterior sobrescribía. Son criterios distintos para el mismo objetivo.
6. **El mensaje de commit no sigue el prefijo convencional** (`feat:`) que usa el repositorio.
7. **El curso no pide calcular el costo en dinero en la actividad.** Registra tokens, pero no aplica `calcular_costo` de la lección 1. Pasar de tokens a dinero queda a criterio de cada uno, con tarifas consultadas en la documentación oficial.
8. **Las páginas 2 y 3 no repiten que la tarifa de salida es distinta.** Al comparar `k=3` con `k=6`, `total_tokens` sube, pero el costo sube menos que eso, porque los tokens que crecen son los de entrada (más baratos en el ejemplo).

---

## 6. Cómo aplicarlo a este repositorio

### Estado actual

- **Índice listo:** `vectorstore/`, colección `asistente_social`, 14 chunks de `corpus_tramites.txt` con ids `doc_0` a `doc_13` y metadata `fuente`.
- **Evaluación del Bloque 27 hecha:** `src/evaluacion_recuperacion.py` con 12 preguntas, promedio precisión 0.444 y recall 0.972 con `k=3`.
- **`vectorstore/` ya está en `.gitignore`:** el preflight de la lección 2 debería pasar.
- **`src/registro_rag.py` existe a medio hacer.** Tiene `PROMPT_TEMPLATE`, `aprox_tokens` y `medir`, pero:
  - apunta a `vectorstore_ejemplo`, que hoy tiene **0 chunks** (el manual de pagos se perdió);
  - importa `cargar_vectorstore` y `formatear_contexto` desde `rag_indexer`;
  - todavía no tiene generación, `usage_metadata` ni escritura del `.jsonl`.

### Ajustes sugeridos

- **Apuntar a `asistente_social`:** `cargar_vectorstore("vectorstore", "asistente_social")` desde `rag_indexer_asistente_social` (resuelve la inconsistencia 2).
- **Tres etapas, como la lección 1:** `embed_query`, `busqueda_vectorial` (con `similarity_search_by_vector`) y `generacion`. Así el registro no mezcla la apertura del índice con la consulta (inconsistencia 3).
- **Mismo modelo de chat que el resto del proyecto** (inconsistencia 4).
- **Preguntas del Bloque 27**, por ejemplo:
  - "¿Qué pasa si el servicio se demora en contestar?"
  - "¿Cuánto cuesta cada consulta al modelo?"
  - "¿Puedo poner mi RUT en una nota?"
- **Una de ellas con `k=3` y `k=6`**, para la prueba 2.

### Entrega

```bash
git add src/registro_rag.py registros_latencia_costo.jsonl
git commit -m "feat: agrega instrumentación de latencia y costo del flujo RAG"
```

Cada corrida hace una llamada de embeddings y una de generación. Con 3 preguntas más la repetición con `k=6` son 8 llamadas. Si aparece un 429, espera un minuto y vuelve a correr.
