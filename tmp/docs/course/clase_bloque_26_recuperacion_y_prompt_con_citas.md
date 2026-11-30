# Bloque 26: recuperación semántica y prompt dinámico con fuente citada

Clase del 13 de noviembre de 2026. Esta guía explica el Bloque 26 del curso (Módulo 2, "Recuperación semántica y prompt dinámico con fuente citada"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Buscar por significado, no por palabra: recuperación semántica | [20426](https://learning-pro.skillnest.com/mod/page/view.php?id=20426) |
| 2 | Por qué la respuesta debe citar su fuente | [20427](https://learning-pro.skillnest.com/mod/page/view.php?id=20427) |
| 3 | Desarrolla tu recuperación y tu prompt dinámico [Actividad práctica] | [20428](https://learning-pro.skillnest.com/mod/page/view.php?id=20428) |

**Este bloque sí tiene entrega:** un script `recuperacion.py` con su commit. El siguiente es el Bloque 27, que mide con precisión y exhaustividad si la recuperación trae lo que debería.

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

Los Bloques 24 y 25 construyeron la mitad **offline** del RAG: partir el corpus, calcular embeddings y guardarlos. Este bloque construye la mitad **por consulta**: dada una pregunta, traer los chunks más parecidos en significado y armar con ellos un prompt que obligue al modelo a citar de dónde sale cada afirmación.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Recuperación semántica | `similarity_search`, `similarity_search_with_score`, `as_retriever` y `DeterministicFakeEmbedding` para probar sin cuota |
| 2 | Citas verificables | Metadata `fuente`, contexto numerado `[1] [2]...`, mapa `citas` y un prompt que exige citar o admitir que no sabe |
| 3 | Actividad: unir ambas sobre tu corpus | `construir_prompt(pregunta)` y reindexar con metadata e ids |

**La idea central:** el RAG reduce las alucinaciones, pero no las elimina. La defensa que controlas tú es que cada afirmación apunte a un chunk concreto, para que una persona pueda verificarla.

---

## 2. Lección 1: buscar por significado, no por palabra

### El problema de la palabra clave

Si alguien pregunta "¿qué pasa si mi conexión tarda demasiado?", un buscador por palabras no encuentra el chunk que responde ("El cliente reintenta hasta 3 veces ante un TimeoutError..."), porque no comparten ninguna palabra. La búsqueda semántica compara el **embedding de la pregunta** con el embedding de cada chunk, y dos frases que significan lo mismo quedan cerca aunque no compartan palabras.

### `similarity_search`: la recuperación básica

```python
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vectorstore = Chroma(persist_directory="vectorstore/", embedding_function=embeddings)

resultados = vectorstore.similarity_search("que pasa si mi conexion tarda demasiado", k=3)
for r in resultados:
    print(r.page_content)
```

- **Recibe la pregunta como texto.** Por dentro calcula su embedding con el mismo modelo con que indexaste (una llamada a la API por pregunta) y busca los `k` vectores más cercanos.
- **Devuelve una lista de `Document`**, del más al menos parecido, cada uno con su `page_content` y su `metadata` tal como se guardaron.
- ⚠️ **La ruta `"vectorstore/"` es relativa** a la carpeta desde donde ejecutas el script. Desde otra carpeta, Chroma crea sin avisar un índice nuevo y vacío, y la búsqueda devuelve `[]`. Usa `os.path.abspath("vectorstore")` o ejecuta siempre desde la raíz.

### Probar sin gastar cuota: `DeterministicFakeEmbedding`

Genera vectores a partir de un hash del texto: no usa red ni cuota, pero **no entiende significado**. Sirve para confirmar que el código tiene la forma correcta (el método, `k`, la metadata), no para evaluar la relevancia.

```python
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_chroma import Chroma

corpus = [
    "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente.",
    "Los errores de autenticacion nunca se reintentan: fallan de inmediato con un ValueError.",
    "El costo de cada llamada se calcula a partir de totalTokenCount y la tarifa vigente por cada 1000 tokens.",
    "El agente de la Unidad 2.4 decide por si mismo que herramienta usar, segun la descripcion de cada una.",
    "Las pruebas unitarias del cliente usan mocks, de forma que la suite completa corre en menos de un segundo.",
]
metadatas = [{"fuente": f"doc{i}.md"} for i in range(len(corpus))]

fake_emb = DeterministicFakeEmbedding(size=16)
vectorstore_demo = Chroma.from_texts(
    corpus, embedding=fake_emb, metadatas=metadatas, collection_name="demo_similarity"
)

for i, r in enumerate(vectorstore_demo.similarity_search("que pasa si la conexion tarda demasiado", k=3), 1):
    print(i, r.page_content[:55], "|", r.metadata)
```

```
1 El costo de cada llamada se calcula a partir de totalTo | {'fuente': 'doc2.md'}
2 Las pruebas unitarias del cliente usan mocks, de forma  | {'fuente': 'doc4.md'}
3 El cliente reintenta hasta 3 veces ante un TimeoutError | {'fuente': 'doc0.md'}
```

El orden **no tiene sentido**: el chunk de costos queda primero y el que responde, tercero. Es lo esperable con vectores de hash. Con `GoogleGenerativeAIEmbeddings`, el mismo código trae primero el del `TimeoutError`.

### `similarity_search_with_score`: cuánto se parecen

```python
for doc_, score in vectorstore_demo.similarity_search_with_score("que pasa si la conexion tarda demasiado", k=3):
    print(round(score, 4), doc_.page_content[:50])
```

```
19.9059 El costo de cada llamada se calcula a partir de to
20.804 Las pruebas unitarias del cliente usan mocks, de f
24.8037 El cliente reintenta hasta 3 veces ante un Timeout
```

**En Chroma el score es una distancia, no una similitud:** por defecto es la distancia euclidiana al cuadrado, y **cuanto más bajo, más parecido**. Es al revés de un porcentaje. Sirve para descartar resultados débiles con un umbral, pero el umbral depende del modelo de embeddings y del corpus.

### `as_retriever`: la interfaz `.invoke()`

```python
retriever = vectorstore_demo.as_retriever(search_kwargs={"k": 2})
resultados = retriever.invoke("cuanto cuesta cada llamada")
```

Es lo mismo que `similarity_search`, pero con la interfaz `.invoke()` de cadenas y agentes. Es la forma que se conecta al resto del flujo RAG.

### Cuándo pasar a embeddings reales

| Para qué | Qué usar |
|---|---|
| Validar la mecánica (método, `k`, metadata) | `DeterministicFakeEmbedding` |
| Saber si la recuperación es **buena** | `GoogleGenerativeAIEmbeddings` contra tu índice real |

⚠️ **No mezcles los dos en un mismo índice.** Los vectores reales tienen 3072 dimensiones y los de prueba 16: la consulta falla o da resultados sin sentido. Usa una colección aparte para la demo.

### Comportamientos que parecen errores y no lo son

- **Índice vacío:** `similarity_search` devuelve `[]` sin lanzar ningún error. Antes de culpar a la consulta, revisa `._collection.count()`.
- **`k` mayor que la cantidad de chunks:** devuelve todos los que hay (con 5 chunks y `k=10`, devuelve 5).
- **Errores reales:** 401 (clave inválida) y 429 `RESOURCE_EXHAUSTED` (cuota). Son los mismos del Bloque 25, ahora en la recuperación, porque cada pregunta calcula un embedding.

---

## 3. Lección 2: por qué la respuesta debe citar su fuente

Esta lección **no llama a ninguna API**: todo corre en local.

### La metadata hace posible citar

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

corpus = [
    "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente. "
    "Los errores de autenticacion nunca se reintentan: fallan de inmediato con un ValueError.",
    "El costo de cada llamada se calcula a partir de totalTokenCount y la tarifa vigente por cada 1000 tokens.",
]
metadatas = [{"fuente": "manual_cliente.md"}, {"fuente": "manual_costos.md"}]

splitter = RecursiveCharacterTextSplitter(chunk_size=90, chunk_overlap=10)
chunks = splitter.create_documents(corpus, metadatas=metadatas)
```

```
'El cliente reintenta hasta 3 veces ante ' -> {'fuente': 'manual_cliente.md'}
'errores de autenticacion nunca se reinte' -> {'fuente': 'manual_cliente.md'}
'El costo de cada llamada se calcula a pa' -> {'fuente': 'manual_costos.md'}
'por cada 1000 tokens.' -> {'fuente': 'manual_costos.md'}
```

**El splitter copia la metadata del documento a cada uno de sus chunks.** Un documento partido en dos produce dos chunks con la misma `fuente`, y no tienes que repetirla a mano.

### Contexto numerado y mapa de citas

```python
def formatear_contexto(chunks_recuperados):
    """Arma un bloque de contexto numerado para el prompt, y un mapa
    numero -> fuente para reconstruir la cita despues."""
    lineas = []
    citas = {}
    for i, doc in enumerate(chunks_recuperados, start=1):
        fuente = doc.metadata.get("fuente", "desconocida")
        lineas.append(f"[{i}] {doc.page_content}")
        citas[i] = fuente
    contexto = "\n\n".join(lineas)
    return contexto, citas
```

- **Devuelve dos cosas:** el `contexto`, que va al prompt, y `citas`, que se queda en tu programa.
- **`start=1`:** las citas que lee una persona empiezan en `[1]`.
- **`.get("fuente", "desconocida")`:** si falta la clave no se cae, pero el error queda en silencio. Revisa la salida.
- **Las claves de `citas` son locales a esta consulta.** `[1]` es "el primer chunk de este contexto", no el documento 1 del corpus. Que `[1]` y `[2]` apunten a la misma fuente es normal: son dos chunks del mismo documento.

```
{1: 'manual_cliente.md', 2: 'manual_cliente.md', 3: 'manual_costos.md', 4: 'manual_costos.md'}
```

### Citas inválidas o alucinadas

El modelo puede citar un número que no estaba en el contexto, como `[99]`. Siempre usa `citas.get(...)`, nunca `citas[n]`:

```python
import re

respuesta = "El cliente reintenta 3 veces [1], pero falla en autenticacion [2]. El costo usa tokens [3] y [99]."
for idx in [int(n) for n in re.findall(r"\[(\d+)\]", respuesta)]:
    print(f"Cita [{idx}]: {citas.get(idx, 'Cita invalida / no encontrada')}")
```

```
Cita [1]: manual_cliente.md
Cita [2]: manual_cliente.md
Cita [3]: manual_costos.md
Cita [99]: Cita invalida / no encontrada
```

(El curso no muestra esta salida; es la que da al ejecutarlo.)

### El prompt dinámico

```python
PROMPT_TEMPLATE = """Responde la pregunta usando SOLO el contexto de abajo. Cita la \
fuente de cada afirmacion con su numero entre corchetes, como [1]. Si el contexto no \
alcanza para responder, dilo explicitamente en vez de inventar.

Contexto:
{contexto}

Pregunta: {pregunta}

Respuesta:"""
```

Tiene tres instrucciones, y ninguna es decorativa:

1. **"SOLO el contexto":** acota la respuesta a lo recuperado.
2. **"Cita... como [1]":** cada afirmación queda trazable con `citas`.
3. **"Si no alcanza, dilo":** sin esta línea, un modelo presionado completa con conocimiento propio, que no se puede verificar ni citar. Eso reintroduce la alucinación que el RAG busca evitar.

### Problemas frecuentes

| Síntoma | Causa |
|---|---|
| Todas las citas dicen `"desconocida"` | Se indexó sin `metadatas`, o algún chunk no tiene la clave `fuente` |
| `IndexError: list index out of range` en `create_documents` | La lista `metadatas` tiene menos elementos que la de textos |

---

## 4. Lección 3: la actividad

Combina las dos lecciones en un solo script sobre **tu** corpus indexado, contra la API real.

### Antes: verificar la clave

```bash
python -c "from dotenv import load_dotenv; load_dotenv(); from langchain_google_genai import GoogleGenerativeAIEmbeddings as G; print(len(G(model='models/gemini-embedding-001').embed_query('prueba')))"
```

Debe imprimir `3072`. Si dice "API key not valid", la clave es inválida; si dice "429 RESOURCE_EXHAUSTED", espera un minuto.

### Paso previo: reindexar con metadata e ids

El curso pide borrar `vectorstore/` y reindexar pasando `metadatas` (para que haya `fuente`) e `ids` predecibles (que el Bloque 27 usará para etiquetar el conjunto de evaluación):

```python
metadatas = [{"fuente": f"doc{i}.md"} for i in range(len(corpus))]
ids = [f"doc{i}" for i in range(len(corpus))]

chunks = splitter.create_documents(corpus, metadatas=metadatas)
vectorstore = Chroma.from_documents(
    documents=chunks, embedding=embeddings, ids=ids, persist_directory="vectorstore/",
)
```

- ⚠️ **Hay que borrar la carpeta antes.** `from_documents` agrega: sin borrar, quedan 10 chunks en vez de 5.
- ⚠️ **`ids` debe tener un elemento por chunk, no por documento.** En el ejemplo coinciden porque ningún documento se parte. Si alguno se parte, `ids` queda corto y `from_documents` falla con `IndexError` (comprobado en local).

### El script: `construir_prompt`

```python
def construir_prompt(pregunta, persist_directory, k=3):
    """Recupera los k chunks mas relevantes y arma el prompt con contexto numerado."""
    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
    vectorstore = Chroma(persist_directory=persist_directory, embedding_function=embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": k})

    chunks_recuperados = retriever.invoke(pregunta)
    contexto, citas = formatear_contexto(chunks_recuperados)
    prompt = PROMPT_TEMPLATE.format(contexto=contexto, pregunta=pregunta)
    return prompt, citas
```

**Se reconecta con `Chroma(...)` y nunca con `from_documents`:** si reindexara, recalcularía todos los embeddings en cada pregunta (ver la diferencia entre ambas en el Bloque 25).

### Qué debe cumplirse siempre

- **`citas` tiene exactamente `k` entradas**, con claves de 1 a `k`.
- **Ningún valor de `citas` es `"desconocida"`.** Todos son fuentes reconocibles de tu proyecto.
- **El prompt contiene tu pregunta exacta** en la línea `Pregunta: ...`.
- **El contexto tiene tantos bloques `[N]` como chunks recuperados**, numerados desde 1 sin saltos.

### Cómo se prueba

1. **Dos preguntas distintas:** el contexto recuperado debe cambiar. Si siempre trae los mismos chunks, la recuperación no es semántica.
2. **Una pregunta que el corpus no responde:** el modelo, con ese prompt, debe decir que no tiene información suficiente.
3. **Una cita a mano:** toma el `[1]` de una respuesta real, búscalo en `citas` y confirma que esa fuente contiene la información.

### Entrega

```bash
git add recuperacion.py requirements.txt
git commit -m "agrega recuperación semántica y prompt dinámico con citas"
git push
```

### Errores frecuentes

- **Reindexar dentro de `construir_prompt`:** debe usar `Chroma(...)`, nunca `from_documents`.
- **Pasar el contexto sin la instrucción de citar:** se pierde la garantía que busca la actividad.
- **Un `k` demasiado alto:** chunks poco relacionados diluyen a los que importan. Empieza con `k=3` o `k=4`, y ajústalo solo con la métrica del Bloque 27.

---

## 5. Inconsistencias del material

Revisadas en local con las versiones instaladas en este repo.

1. **`construir_prompt` y la reindexación no usan `collection_name`.** Sin él, Chroma usa la colección por defecto `langchain`. Si indexaste con un nombre propio (como recomienda el Bloque 25), la recuperación abre una colección **vacía**, devuelve `[]` sin error, y además la crea dentro de tu índice. Pasa el mismo `collection_name` al indexar y al recuperar.
2. **El ejemplo de `ids` solo sirve si cada documento da un chunk.** El curso lo advierte en una nota, pero el código arma los ids por documento. Con documentos que se parten, falla con `IndexError`. Los ids deben armarse por chunk, por ejemplo `f"{doc}-{n}"`.
3. **La prueba 2 necesita llamar al modelo, pero el script no lo hace.** `construir_prompt` solo arma e imprime el prompt. Para comprobar que el modelo admite no saber, hay que enviarle ese prompt al LLM (por ejemplo, con `ChatGoogleGenerativeAI(...).invoke(prompt)`).
4. **La actividad supone que el Bloque 24 se indexó sin metadata.** Si tu indexación ya pasaba `metadatas` con `fuente`, solo te faltan los ids.
5. **`GEMINI_API_KEY` en todo el bloque.** `GoogleGenerativeAIEmbeddings` lee sola `GEMINI_API_KEY` o `GOOGLE_API_KEY` del entorno. Con otro nombre de variable, hay que pasar `api_key=` explícito.
6. **El script final de la lección 2 usa `citas[1]`** justo después de recomendar `citas.get(...)` para no caerse con citas inválidas. Además, la variable `respuesta_modelo` se define pero no se usa.
7. **Se crea el objeto de embeddings y se reconecta a Chroma en cada llamada** a `construir_prompt`. No gasta API (eso ocurre solo al buscar), pero en un servicio conviene abrir el vector store una sola vez.
8. **Entrega `requirements.txt` sin dependencias nuevas.** Todas las del bloque ya venían del Bloque 24.

---

## 6. Cómo aplicarlo a este repositorio

### Lo que ya tienes

`src/indexar_corpus.py` (Bloque 24) indexa en `vectorstore/`, colección `asistente_social`, **con metadata `fuente`** en cada chunk: 8 documentos, 10 chunks. La parte de metadata de la actividad ya está hecha.

### Lo que falta para la actividad

1. **Ids por chunk.** El índice actual tiene ids aleatorios (UUID). Como tu corpus tiene documentos que se parten en 2 chunks, los ids deben armarse por chunk, por ejemplo a partir de un id corto de cada documento más el número del chunk (`f01-0`, `rsh_solicitud-0`, `rsh_solicitud-1`). Después hay que borrar `vectorstore/` y reindexar una vez.
2. **`src/recuperacion.py`**, con `formatear_contexto`, `PROMPT_TEMPLATE` y `construir_prompt`, adaptado a:
   - `collection_name="asistente_social"`, el mismo que al indexar (inconsistencia 1).
   - `api_key=API_KEY`, porque tu `.env` usa `API_KEY` y no `GEMINI_API_KEY` (inconsistencia 5).
   - La misma ruta `vectorstore/`, ejecutando desde la raíz del repo.
3. **Preguntas de prueba sugeridas para tu corpus:**
   - "¿Dónde actualizo mi tramo de Fonasa?": debería traer el chunk de `TRAMITES, F01`.
   - "¿Qué pasa si el modelo no responde?": debería traer el de `con_reintento`, sin compartir palabras clave.
   - **Pregunta sin respuesta:** "¿Cuál es el monto del bono de invierno?". El corpus no tiene montos ni normativa, así que el modelo debe decir que no tiene información. Es la prueba 2, y coincide con la regla del proyecto de no inventar montos ni tramos.
4. **Entrega:** `git add src/recuperacion.py src/indexar_corpus.py`. `requirements.txt` no cambia.

### Relación con la estrategia del corpus

`docs/estrategia_rag_corpus.md` propone agregar `institucion` y `tipo` a la metadata. Si los agregas en la misma reindexación de los ids, te ahorras reindexar dos veces. `citas` puede seguir mostrando solo `fuente`.
