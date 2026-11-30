# Bloque 25: la receta de indexación, troubleshooting de vector stores y réplica guiada

Clase del 12 de noviembre de 2026. Esta guía explica el Bloque 25 del curso (Módulo 2, Unidad 2.5, "Réplica guiada de indexación sobre corpus de ejemplo"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Cómo indexar y persistir un corpus en un vector store | [20423](https://learning-pro.skillnest.com/mod/page/view.php?id=20423) |
| 2 | Guía de troubleshooting de vector stores | [20424](https://learning-pro.skillnest.com/mod/page/view.php?id=20424) |
| 3 | Indexación y persistencia de tu corpus de ejemplo | [20425](https://learning-pro.skillnest.com/mod/page/view.php?id=20425) |

**Este bloque no tiene entrega ni commit.** La página 3 es una réplica para tu propio aprendizaje. El siguiente es el Bloque 26, "Buscar por significado, no por palabra", que construye la otra mitad del RAG: recuperar y armar el prompt.

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

El Bloque 24 explicó **por qué** existe cada pieza (chunking, embeddings, vector store). Este bloque no agrega nada técnico nuevo: **ordena lo mismo en una receta reutilizable**, junta todos los errores en un solo lugar y te hace repetirla sobre un corpus que no es el tuyo.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | La receta en 5 pasos, como dos funciones | Ids explícitos para agregar o borrar chunks sin re-indexar todo; cuándo sí hay que re-indexar |
| 2 | Troubleshooting por etapa | `collection_name` explícito, ruta absoluta, reintento ante 429, dimensiones mezcladas |
| 3 | Réplica sobre una política de devoluciones ficticia | Verificar la integridad de los chunks antes de gastar llamadas a la API |

La idea que atraviesa el bloque: **un índice desactualizado o mezclado no avisa con un error**. Sigue respondiendo, pero con contenido viejo o vectores incompatibles.

---

## 2. Lección 1: la receta en cinco pasos

| Paso | Qué se hace | Con qué |
|---|---|---|
| 1️⃣ | Reunir el corpus: textos relacionados entre sí | Una lista de `str`, o rutas a archivos |
| 2️⃣ | Partir en chunks, con un `chunk_size` acorde al tamaño de una idea completa | `RecursiveCharacterTextSplitter` |
| 3️⃣ | Calcular el embedding de cada chunk | `GoogleGenerativeAIEmbeddings` |
| 4️⃣ | Guardar chunks y vectores juntos en disco | `Chroma.from_documents(..., persist_directory=...)` |
| 5️⃣ | Verificar reconectándose **desde otro proceso**, sin recalcular | `Chroma(persist_directory=...)` |

### La receta como dos funciones

```python
import os
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

def indexar_corpus(corpus, persist_directory, chunk_size=200, chunk_overlap=30):
    """Parte, calcula embeddings y persiste un corpus. Devuelve el vector store."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = splitter.create_documents(corpus)

    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_directory,
    )
    print(f"Indexados {len(chunks)} chunks en {persist_directory}")
    return vectorstore

def cargar_vectorstore(persist_directory):
    """Reconecta a un vector store ya indexado, sin recalcular nada."""
    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
    return Chroma(persist_directory=persist_directory, embedding_function=embeddings)
```

- **`indexar_corpus` cubre los pasos 2 a 4 y `cargar_vectorstore` el paso 5.** Separarlos permite indexar otro corpus llamando a la misma función con otros argumentos, sin copiar el cuerpo.
- **`cargar_vectorstore` no llama a la API.** Crea el objeto de embeddings, pero solo lo usará después para convertir las preguntas en vectores.

Para probarla, al final del script:

```python
corpus = [
    "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente.",
    "El costo de cada llamada se calcula a partir de totalTokenCount.",
    "Las pruebas unitarias del cliente usan mocks y corren en menos de un segundo.",
]

indexar_corpus(corpus, "vectorstore/")

vectorstore = cargar_vectorstore("vectorstore/")
print(vectorstore._collection.count())
```

```
Indexados 3 chunks en vectorstore/
3
```

Si los dos números coinciden, la persistencia funcionó.

### Elegir `chunk_size`: un trade-off, no una regla

El curso usó tres valores distintos: 110 (Bloque 24), 200 (default de `indexar_corpus`) y 150 (réplica de la lección 3). **No es una inconsistencia**: no existe un valor correcto para todos los corpus.

| Opción | A favor | En contra |
|---|---|---|
| 🔹 Chico (~100 caracteres) | Una idea por chunk: embedding preciso, se recupera justo lo pedido | Corta ideas que no caben enteras; obliga a recuperar más chunks o subir el overlap |
| 🔷 Grande (~500 o más) | Casi nunca corta una idea | Mezcla temas: el embedding es un promedio de todos y no es preciso para ninguno |
| 🔁 `chunk_overlap` | No pierde contexto justo en el corte | Cada carácter repetido se procesa y se guarda dos veces, sin agregar cobertura |

**No hay fórmula que reemplace probar.** Corre dos o tres valores sobre ejemplos reales de tu corpus y compara los chunks a simple vista, como en el Bloque 24.

### Agregar o borrar chunks sin re-indexar: ids explícitos

Para **agregar documentos nuevos** a un corpus que por lo demás no cambió:

```python
nuevos_chunks = splitter.create_documents(["... un documento nuevo del corpus ..."])

# ids explícitos: permiten reemplazar o borrar chunks puntuales más adelante
ids_nuevos = [f"doc_nuevo_{i}" for i in range(len(nuevos_chunks))]

vectorstore.add_documents(nuevos_chunks, ids=ids_nuevos)
print(f"Agregados {len(nuevos_chunks)} chunks nuevos, sin recalcular los existentes")

# borrar chunks puntuales por id, sin tocar el resto del índice
vectorstore.delete(ids=["doc_nuevo_0"])
```

- **`add_documents` solo calcula los embeddings de los chunks nuevos.** Es mucho más barato que re-indexar todo.
- **Sin ids, Chroma genera uno aleatorio por chunk.** Funciona, pero después no puedes borrar ni reemplazar un chunk puntual sin buscarlo antes por contenido.
- **Si vas a actualizar el corpus por partes** (el curso menciona el Gate 2), conviene usar desde el principio **ids predecibles, por documento de origen**.

### Cuándo sí hay que re-indexar desde cero

| Cambio | Por qué obliga a re-indexar |
|---|---|
| ✏️ Editar o quitar documentos del corpus | El índice no se actualiza solo cuando cambia el texto fuente |
| 🔢 Cambiar de modelo de embeddings | Los vectores de dos modelos no son comparables, **aunque tengan la misma cantidad de dimensiones** |
| ✂️ Cambiar `chunk_size` o la estrategia de chunking | Los chunks guardados no se vuelven a partir solos |

**Ninguno de los tres avisa con un error.** El índice sigue respondiendo, solo que con contenido desactualizado o con vectores de dos modelos mezclados.

### Problemas frecuentes

| Síntoma | Causa |
|---|---|
| `API key not valid` o falta la clave | Revisa la línea de la clave en `.env` (sin comillas ni espacios de más) y que `load_dotenv()` corra antes de crear los embeddings. Vuelve a correr desde cero: no hay progreso parcial |
| `429 RESOURCE_EXHAUSTED` | Límite por minuto del tier gratuito. Espera un minuto, o prueba con un corpus más chico |
| `ModuleNotFoundError: No module named 'langchain_chroma'` | Entorno virtual inactivo o falta `pip install langchain-chroma chromadb` |
| `PermissionError` o `attempt to write a readonly database` | Sin permiso de escritura en la carpeta, u otro programa tiene abierto el índice. Usa una carpeta del proyecto |
| `cargar_vectorstore` da conteo 0 | `persist_directory` distinto al de la indexación, o se cargó antes de indexar |

---

## 3. Lección 2: troubleshooting de vector stores

### Requisitos que evitan la mayoría de los errores

- **Entorno virtual activo y Python 3.10 o superior.**
- **Dependencias instaladas dentro del entorno y anotadas en `requirements.txt`:** `langchain-google-genai`, `langchain-text-splitters`, `langchain-chroma`, `chromadb` y `python-dotenv`.
- **Clave en `.env`**, con `load_dotenv()` antes de crear los embeddings.
- **Carpeta de persistencia con permiso de escritura**, dentro del repositorio.

### Punto de partida: ruta absoluta y colección con nombre

**Usa exactamente los mismos dos valores** al indexar y al consultar:

```python
import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

PERSIST_DIR = os.path.abspath("vectorstore")
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

vectorstore = Chroma(
    collection_name="corpus_ejemplo",
    embedding_function=embeddings,
    persist_directory=PERSIST_DIR,
)

print("Ruta del índice:", PERSIST_DIR)
print("Colección:", vectorstore._collection.name)
print("Chunks:", vectorstore._collection.count())
```

```
Ruta del índice: /ruta/completa/a/tu/proyecto/vectorstore
Colección: corpus_ejemplo
Chunks: 0
```

- **`os.path.abspath`** evita que dos scripts corridos desde carpetas distintas apunten a índices distintos sin darse cuenta.
- **`Chunks: 0`** es lo esperado si todavía no indexaste: abrir una colección que no existe la crea vacía, no da error.
- **Cada error de la guía es una desviación de este punto de partida.**

### Errores por etapa

| Etapa | Síntoma | Causa y solución |
|---|---|---|
| 📦 Instalación | `RuntimeError: ... unsupported version of sqlite3 ...` | sqlite3 del sistema < 3.35 (algunos Linux). Instala `pysqlite3-binary` y aplica el parche **antes** de cualquier import de Chroma |
| 📦 Instalación | `ModuleNotFoundError` de `langchain_chroma`, `langchain_text_splitters` o `langchain_google_genai` | Falta el paquete. Si lo instalaste a mano y no está en `requirements.txt`, va a faltar en cualquier entorno nuevo: es el criterio no compensable del Gate 1 |
| 🔑 Autenticación | `ValidationError: ... API key required for Gemini Developer API` | **No llegó a la red.** La variable no existe, o `load_dotenv()` no se llamó antes |
| 🔑 Autenticación | `API key not valid. Please pass a valid API key.` | **Sí viene de la API.** La clave existe pero no es válida: expiró, está mal escrita o es de otro proyecto |
| ⏳ Cuota | `429 RESOURCE_EXHAUSTED` al indexar | Límite por minuto del modelo de embeddings. Reintentar con espera (código abajo) |
| 💾 Persistencia | `count()` da 0 después de re-indexar | `persist_directory` no es exactamente el mismo: una barra de más, o una ruta relativa resuelta desde otro directorio. Imprime `os.path.abspath(...)` en ambos scripts |
| 💾 Persistencia | `PermissionError` al crear la carpeta | Sin permiso en esa ruta. Usa una ruta del repositorio |
| 🧩 Consistencia | `InvalidArgumentError: Collection expecting embedding with dimension of 768, got 1536` | Se agregaron vectores de otro modelo a una colección existente. **No fuerces la escritura**: borra la carpeta y re-indexa todo con el modelo nuevo |
| 🧩 Consistencia | La recuperación trae resultados sin relación con la pregunta | Antes de culpar al modelo, descarta vectores de dos modelos mezclados (a veces no da error). Ante la duda, borra y re-indexa |
| 🗂️ Colección | `InvalidArgumentError: Validation error: name: Expected a name containing 3-512 characters from [a-zA-Z0-9._-] ...` | `collection_name` con espacios, acentos o símbolos. Usa algo como `corpus_ejemplo` |
| 🗂️ Colección | Corpus de dos proyectos mezclados, sin error | Ambos usaron el nombre por defecto, `"langchain"`, y en algún momento la misma carpeta. Dale a cada corpus **un `collection_name` propio**, no solo una carpeta distinta |

### Reintento ante 429, con espera que se duplica

```python
import time

def con_reintentos(operacion, max_intentos=4, espera_inicial=5):
    espera = espera_inicial
    for intento in range(1, max_intentos + 1):
        try:
            return operacion()
        except Exception as error:
            mensaje = str(error)
            es_limite = "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje
            if not es_limite or intento == max_intentos:
                raise
            print(f"Límite de peticiones alcanzado. Reintento {intento} de {max_intentos - 1} en {espera} s...")
            time.sleep(espera)
            espera *= 2

vectorstore = con_reintentos(
    lambda: Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="corpus_ejemplo",
        persist_directory=PERSIST_DIR,
    )
)
```

- **Solo reintenta el límite de peticiones.** Cualquier otro error se relanza de inmediato: una clave inválida no se arregla esperando.
- **Esperas de 5, 10 y 20 segundos:** 4 intentos significan 3 reintentos.
- **El último fallo se relanza con `raise`**, para que no quede oculto.
- **El `lambda`** retrasa la llamada: `con_reintentos` recibe la operación sin ejecutarla, y la ejecuta en cada intento.
- **Es la misma idea que `con_reintento` del Módulo 2** (`src/cliente.py`), pero para 429 en vez de `TimeoutError`, y sin jitter.

---

## 4. Lección 3: réplica guiada sobre un corpus de ejemplo

**No se entrega ni se commitea.** El curso sugiere correrla en una carpeta de prueba fuera del repositorio, en un archivo `replica_ejemplo.py` donde los bloques van uno debajo del otro.

¿Por qué repetir? Con tu propio corpus, un paso puede haber funcionado por suerte o por copiar sin entender. Un corpus distinto, **con resultado esperado exacto**, confirma que dominas los cinco pasos.

### El corpus: una política de devoluciones ficticia

Es de un dominio distinto al tuyo a propósito, para que no te apoyes en lo que ya sabes de memoria:

```python
corpus_ejemplo = [
    "Los pedidos se pueden cancelar dentro de las primeras 24 horas despues de "
    "realizados, sin costo adicional.",
    "Las devoluciones se aceptan hasta 30 dias despues de la entrega, siempre que "
    "el producto este sin usar.",
    "El reembolso se procesa en un plazo de 5 a 10 dias habiles despues de recibir "
    "el producto devuelto.",
    "Los productos en oferta o liquidacion no tienen devolucion, salvo defecto de "
    "fabrica.",
    "El envio de una devolucion corre por cuenta del cliente, excepto cuando el "
    "producto llego danado.",
]
```

### Pasos 1 y 2: chunking

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(chunk_size=150, chunk_overlap=20)
chunks = splitter.create_documents(corpus_ejemplo)

print(f"{len(chunks)} chunks generados")
for i, chunk in enumerate(chunks):
    print(f"--- chunk {i} ({len(chunk.page_content)} caracteres) ---")
    print(chunk.page_content)
```

```
5 chunks generados
--- chunk 0 (106 caracteres) ---
Los pedidos se pueden cancelar dentro de las primeras 24 horas despues de realizados, sin costo adicional.
--- chunk 1 (103 caracteres) ---
Las devoluciones se aceptan hasta 30 dias despues de la entrega, siempre que el producto este sin usar.
--- chunk 2 (99 caracteres) ---
El reembolso se procesa en un plazo de 5 a 10 dias habiles despues de recibir el producto devuelto.
--- chunk 3 (85 caracteres) ---
Los productos en oferta o liquidacion no tienen devolucion, salvo defecto de fabrica.
--- chunk 4 (97 caracteres) ---
El envio de una devolucion corre por cuenta del cliente, excepto cuando el producto llego danado.
```

El documento más largo mide 106 caracteres, así que con 150 **ninguno se divide**: 5 documentos dan 5 chunks. Lo comprobé localmente con `langchain-text-splitters 1.1.3` y sale idéntico.

### Paso extra: verificar la integridad, gratis y antes de gastar llamadas

```python
vacios = [i for i, c in enumerate(chunks) if not c.page_content.strip()]
textos = [c.page_content for c in chunks]
hay_duplicados = len(textos) != len(set(textos))
total_chars_chunks = sum(len(c.page_content) for c in chunks)
total_chars_corpus = sum(len(d) for d in corpus_ejemplo)

print("chunks vacios:", vacios)
print("hay duplicados:", hay_duplicados)
print("total de caracteres en los chunks:", total_chars_chunks)
print("total de caracteres en el corpus original:", total_chars_corpus)
```

```
chunks vacios: []
hay duplicados: False
total de caracteres en los chunks: 490
total de caracteres en el corpus original: 490
```

| Resultado | Cómo leerlo |
|---|---|
| Totales iguales | Ningún documento se dividió, así que no hubo overlap |
| Total de chunks **mayor** que el del corpus | **Esperable** si algún documento se dividió: la diferencia es el texto repetido por el overlap |
| `vacios` con algún índice, o `hay_duplicados` en `True` | **Señal de alerta**: revisa el splitter o el corpus |

### Pasos 3 y 4: embeddings e indexación

```python
import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()
if not os.environ.get("GEMINI_API_KEY"):
    raise SystemExit('Falta GEMINI_API_KEY. Defínela en tu archivo ".env" y vuelve a ejecutar.')

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

try:
    vectorstore_ejemplo = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory="vectorstore_ejemplo/",
    )
except Exception as error:
    mensaje = str(error)
    if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
        print("Límite de peticiones alcanzado. Espera un minuto y vuelve a ejecutar.")
    elif "API key" in mensaje or "401" in mensaje or "403" in mensaje:
        print('La API rechazó tu clave. Revisa el valor de GEMINI_API_KEY en tu ".env".')
    else:
        print("No se pudo indexar el corpus:", type(error).__name__)
    print("Detalle técnico:", mensaje)
    raise SystemExit(1)

print(f"Indexados {len(chunks)} chunks en vectorstore_ejemplo/")
```

```
Indexados 5 chunks en vectorstore_ejemplo/
```

**Ojo a la carpeta: es `vectorstore_ejemplo/`, no `vectorstore/`.** Con la misma carpeta, la política de devoluciones y tu corpus terminarían en el mismo índice (los dos usan la colección por defecto).

### Paso 5: verificar la persistencia

```python
vectorstore_ejemplo_recargado = Chroma(
    persist_directory="vectorstore_ejemplo/",
    embedding_function=embeddings,
)
print(vectorstore_ejemplo_recargado._collection.count())
```

```
5
```

### Si no coincide con el resultado esperado

| Síntoma | Causa |
|---|---|
| El conteo de chunks no da 5 | Casi siempre `chunk_size` distinto de 150 (por ejemplo, el 110 o el 200 de antes), o un elemento del corpus quedó afuera |
| `Falta GEMINI_API_KEY` o `ValidationError` sobre la clave | `.env` en otra carpeta que desde donde ejecutas, la línea no es exactamente `GEMINI_API_KEY=tu_clave`, o falta `python-dotenv` |
| `La API rechazó tu clave` | La variable existe, pero el valor no sirve. Genera una clave nueva |
| `Límite de peticiones alcanzado` | Muchas ejecuciones seguidas. Espera un minuto |
| Otro error | Consulta la guía de la lección 2 |

---

## 5. Inconsistencias del material

- **`con_reintentos` de la lección 2 no corre si se copia tal cual.** La página mezcla tabulaciones y espacios en la indentación; al compilar el fragmento copiado da `TabError: inconsistent use of tabs and spaces in indentation` (lo comprobé con `py_compile`). En esta guía aparece reindentado con espacios. Los otros fragmentos también mezclan tabulaciones y espacios, pero compilan.
- **La lección 2 recomienda un `collection_name` explícito, y las lecciones 1 y 3 no lo usan.** `indexar_corpus`, `cargar_vectorstore` y la réplica dejan el nombre por defecto, `"langchain"`. Es justo la causa de "colecciones fantasma" que describe la lección 2. En la réplica funciona porque la carpeta es otra.
- **La lección 1 se contradice sobre los cambios del corpus.** Dice que editar o quitar documentos "obliga a repetir los cinco pasos completos", y en el mismo punto agrega "al menos sobre los documentos que cambiaron". Con ids explícitos y `delete` + `add_documents` (de la misma lección) se puede actualizar solo esos documentos. Re-indexar todo solo es obligatorio al cambiar el modelo o el chunking.
- **La clave sigue siendo `GEMINI_API_KEY` y se lee sin `api_key=`.** Depende de que `langchain-google-genai` la encuentre sola en el entorno. Funciona con ese nombre o con `GOOGLE_API_KEY`, no con otro.
- **La réplica no maneja una segunda ejecución.** Volver a correr `replica_ejemplo.py` sobre la misma carpeta agrega los 5 chunks otra vez, y el paso 5 da `10`. Es el mismo problema del Bloque 24 y la lección no lo menciona. Antes de repetirla, borra `vectorstore_ejemplo/`.
- **Referencias de navegación corridas.** La lección 1 dice que el 150 es "de la siguiente lección", pero está en la lección 3. La lección 3 habla de "si en la lección anterior indexaste tu propio corpus", y eso fue en el Bloque 24. También dice "la receta del Bloque 25", aunque la receta solo condensa lo del Bloque 24.
- **El corpus de ejemplo va sin tildes ni eñes** ("despues", "danado"). No cambia el conteo de chunks que espera la lección, pero no es buen modelo para un corpus en español.

---

## 6. Cómo aplicarlo a este repositorio

### En `main` (ejercicios del curso)

**Tu `src/indexar_corpus.py` del Bloque 24 ya cumple la mayor parte de la lección 2:**

| Recomendación del bloque | En tu script |
|---|---|
| `collection_name` explícito y válido | ✅ `COLECCION = "asistente_social"` (cumple las reglas de nombres de Chroma) |
| Mismo nombre y carpeta al indexar y al recargar | ✅ Las dos funciones usan las mismas constantes |
| No duplicar al re-indexar | ✅ Se detiene si `vectorstore/` ya existe |
| Clave validada antes de llamar | ✅ Con `API_KEY`, que es el nombre de tu `.env`, pasada con `api_key=` |
| Errores de la API distinguidos | ✅ 429, clave rechazada y otro error |
| Ruta absoluta | ❌ `PERSIST_DIRECTORY = "vectorstore/"` es relativa |
| Reintento ante 429 | ❌ Solo informa y termina |
| Ids explícitos | ❌ Chroma genera ids aleatorios |
| Funciones reutilizables tipo `indexar_corpus` / `cargar_vectorstore` | Parcial: `indexar()` y `verificar()` existen, pero el corpus y la carpeta son constantes del módulo |

Lo que conviene llevar, en orden de utilidad para el Bloque 26:

1. **Ruta anclada al repositorio, no al directorio actual.** Hoy, si corres el script desde `src/`, crea `src/vectorstore/` y el script de consulta del Bloque 26 no lo encuentra. Basta con una línea:
   ```python
   PERSIST_DIRECTORY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vectorstore")
   ```
   No hace falta tocar `.gitignore`: el patrón `vectorstore/` ya ignora la carpeta en cualquier nivel.
2. **Una función `cargar_vectorstore()`** que devuelva el `Chroma` recargado, para que el Bloque 26 la importe en vez de repetir la configuración. Hoy `verificar()` arma ese objeto pero no lo devuelve.
3. **Ids por documento de origen**, si piensas agregar normativa de a poco. Ya tienes el campo `fuente` en la metadata; un id como `f"{n}_{i}"` (número de documento y de chunk) permite borrar y reemplazar un documento sin re-indexar todo. Con 7 documentos y 8 chunks, re-indexar todo cuesta 8 llamadas, así que **no es urgente**.
4. **El chequeo de integridad** (vacíos, duplicados, totales) cabe en el modo `comparar`, que ya corre local sin API.
5. **El reintento ante 429** solo vale la pena cuando el corpus crezca. Con 8 chunks no se ha alcanzado el límite.

**La réplica de la lección 3** se puede correr fuera del repositorio, como sugiere el curso, por ejemplo en el scratchpad o en `/tmp`. Dos cuidados si la corres dentro:
- **`.gitignore` ignora `vectorstore/`, pero no `vectorstore_ejemplo/`.** Los patrones no coinciden, así que esa carpeta aparecería en `git status`.
- **La réplica lee `GEMINI_API_KEY`**, y tu `.env` define `API_KEY`. Cambia la verificación y pasa `api_key=os.getenv("API_KEY")`, como en `src/indexar_corpus.py`.

### En `proyecto_asistente_social` (la aplicación)

Este bloque da la forma que conviene para la capa de indexación de la app:
- **Un módulo con `indexar_corpus(corpus, persist_directory, ...)` y `cargar_vectorstore(...)`**, con `collection_name` y ruta absoluta fijos en un solo lugar. Los usarían un comando aparte de carga de normativa y el camino `normativa` de `app/peticiones.py`.
- **Ids estables por documento de normativa.** Cuando cambie una norma, se borran y se vuelven a agregar solo sus chunks.
- **Re-indexar todo solo al cambiar el modelo de embeddings o el chunking.** Conviene guardar el nombre del modelo en la metadata, o en el nombre de la colección, para detectar una mezcla antes de que aparezca como recuperación sin sentido.
