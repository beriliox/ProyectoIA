# Bloque 24: RAG por dentro, chunking, embeddings y vector store

Clase del 12 de noviembre de 2026. Esta guía explica el Bloque 24 del curso (Módulo 2, Unidad 2.5, "Indexación del corpus y persistencia de embeddings"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | RAG por dentro: chunking, embeddings y vector stores | [20420](https://learning-pro.skillnest.com/mod/page/view.php?id=20420) |
| 2 | Dos estrategias de chunking, comparadas en vivo | [20421](https://learning-pro.skillnest.com/mod/page/view.php?id=20421) |
| 3 | Indexa tu corpus y persiste los embeddings en un vector store [Actividad práctica] | [20422](https://learning-pro.skillnest.com/mod/page/view.php?id=20422) |

Con este bloque **empieza la Unidad 2.5 (RAG)**, que llega hasta el Bloque 28 y desemboca en el Gate 2, "servicio IA modular con RAG". El siguiente es el Bloque 25, una réplica guiada de la indexación sobre un corpus de ejemplo.

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

La herramienta de documentación de los agentes era un diccionario fijo con un `if clave in consulta.lower()`. Eso solo encuentra **coincidencias literales**: si alguien pregunta "cuántos intentos hace el cliente antes de rendirse" en vez de "reintentos", no encuentra nada, aunque la respuesta esté en el texto.

RAG (*retrieval-augmented generation*) cambia la pregunta: en vez de "¿esta palabra aparece en el texto?", pregunta **"¿este fragmento significa algo parecido a lo que se pregunta?"**.

RAG tiene dos etapas:

| Etapa | Cuándo corre | Pasos |
|---|---|---|
| 📥 Indexar | **Una vez**, o cuando cambia el corpus | (1) partir en chunks → (2) embedding de cada chunk → (3) guardar en el vector store |
| 🔎 Recuperar y responder | **En cada consulta** | (4) embedding de la pregunta → (5) pedir los chunks más cercanos → (6) pasarlos al modelo dentro del prompt |

**Este bloque cubre solo la etapa de indexar** (pasos 1 a 3). La recuperación llega en el Bloque 26.

El modelo **nunca "memoriza" el corpus**: recibe los chunks como contexto en cada llamada, igual que cualquier texto que pongas en un prompt.

| Pieza | Qué hace | Lección |
|---|---|---|
| 🧩 Chunking | Parte cada documento en fragmentos, para recuperar la porción que responde y no el documento entero | 1 y 2 |
| 🔢 Embeddings | Convierte cada chunk (y cada pregunta) en un vector que representa su **significado** | 1 |
| 🗄️ Vector store | Guarda los vectores y responde en milisegundos cuáles son los más cercanos a una consulta | 1 y 3 |

**Dependencias nuevas:** `langchain-chroma` y `chromadb`. `langchain-text-splitters` y `langchain-google-genai` ya están instalados.

---

## 2. Lección 1: RAG por dentro

Es una lección conceptual, con demos cortas y **sin entrega**. Las demos hacen llamadas reales a la API de embeddings.

### Chunking: por qué no indexar documentos enteros

Un manual de 20 páginas casi nunca es la unidad correcta para recuperar:
- **Es demasiado grande** para caber cómodo en un prompt.
- **Mezcla demasiados temas** como para ser "relevante" de forma precisa.

El tamaño del chunk **es una decisión de diseño, no un número universal**. La lección 2 lo compara en vivo.

### Embeddings: un vector que representa significado

Dos textos con significados parecidos producen vectores **numéricamente cercanos**, aunque no compartan ni una palabra. "El cliente reintenta ante un error" y "cuántos intentos hace la aplicación cuando algo falla" quedan cerca, porque hablan de lo mismo.

Generar un embedding también es una llamada a un modelo, pero a uno distinto: **recibe texto y devuelve un vector**, no una respuesta redactada. El curso lo prueba con `prueba_embeddings.py`:

```python
import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# 1. Cargar las variables del archivo .env
load_dotenv()

# 2. Verificar la clave antes de llamar a la API
if not os.environ.get("GEMINI_API_KEY"):
    raise SystemExit('Falta GEMINI_API_KEY. Defínela en tu archivo ".env" y vuelve a ejecutar.')

# 3. Inicializar el modelo de embeddings
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

# 4. Llamar a la API e informar con claridad cualquier fallo
try:
    vector = embeddings.embed_query("El cliente reintenta ante un error")
except Exception as error:
    mensaje = str(error)
    if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
        print("Límite de peticiones alcanzado. Espera un minuto y vuelve a ejecutar.")
    elif "API key" in mensaje or "401" in mensaje or "403" in mensaje:
        print('La API rechazó tu clave. Revisa el valor de GEMINI_API_KEY en tu ".env".')
    else:
        print("No se pudo generar el embedding:", type(error).__name__)
    print("Detalle técnico:", mensaje)
    raise SystemExit(1)

# 5. Mostrar el resultado
print(len(vector))
print(vector[:5])
```

```
3072
[0.013427, -0.029881, 0.041206, -0.007712, 0.058340]
```

- **`3072` es fijo** para `gemini-embedding-001`: es el tamaño del vector por defecto. Se puede reducir con `output_dimensionality`, pero no hace falta.
- **Los cinco números van a ser otros en tu ejecución**, y eso está bien. Ningún número individual importa; importa qué tan cerca queda este vector del vector de otro texto.
- **`embed_query`** calcula el vector de un texto. Para muchos chunks a la vez existe `embed_documents`, que es lo que usa Chroma por dentro.

### Tres prácticas al llamar a una API de IA

| Práctica | Por qué |
|---|---|
| 🛡️ Proteger solo la llamada externa | El `try` envuelve solo la línea que depende de la red. Si envolviera todo el script, un error de programación tuyo quedaría escondido detrás del mismo mensaje |
| ⚠️ Nunca silenciar el error | Informar qué pasó y terminar con `SystemExit(1)`, para que quien lance el script sepa que falló |
| 🔎 Distinguir el tipo de fallo | Un 429 se resuelve esperando; una clave rechazada no se arregla reintentando, se corrige |

Capturar `Exception` es deliberado y **solo en el borde del programa**. En código real conviene capturar los errores específicos y reintentar con espera creciente, como `con_reintento` de la Unidad 2.1.

### Vector store: Chroma, local y persistido en disco

Comparar la pregunta contra todos los chunks, uno por uno, sería lentísimo apenas el corpus creciera. Un vector store guarda los embeddings **ya calculados** y responde con eficiencia "¿cuáles son los vectores más cercanos a este?".

El curso usa **Chroma**: corre local, guarda en una carpeta del repositorio y no necesita servidor ni cuenta en otro proveedor.

```bash
pip install langchain-chroma chromadb
```

Ejemplo mínimo, reutilizando `embeddings`:

```python
from langchain_chroma import Chroma

vector_store = Chroma(
    collection_name="ejemplo_rag",
    embedding_function=embeddings,
    persist_directory="./chroma_db",
)
vector_store.add_texts(["El cliente realiza hasta tres reintentos en caso de error de red."])
print("Chunk guardado exitosamente en Chroma.")
```

`add_texts` calcula el embedding del texto (una llamada a la API) y lo guarda junto al texto en `./chroma_db`.

**Parche de sqlite3 (sobre todo en Linux).** Si al importar Chroma aparece `RuntimeError: Your system has an unsupported version of sqlite3. Chroma requires sqlite3 >= 3.35.0`, instala `pip install pysqlite3-binary` y pon esto **al principio del script**, antes de cualquier import de Chroma:

```python
__import__("pysqlite3")
import sys
sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
```

En macOS y en Python recientes normalmente no hace falta.

### Qué NO resuelve RAG por sí solo

- **No garantiza una respuesta correcta, sino una respuesta con contexto.** Si se recupera un chunk que no responde (porque el corpus no cubre el tema, o porque el chunking cortó la información a la mitad), el modelo responde igual con ese contexto insuficiente, **sin avisar**. Por eso el Bloque 27 mide la recuperación: "tener RAG" no es lo mismo que "tener RAG que recupera bien".
- **No elimina el costo.** Cada consulta hace al menos dos llamadas (embedding de la pregunta y respuesta final), más el costo fijo de un embedding por chunk al indexar. Lo que cambia es que cada consulta paga solo por los chunks relevantes, no por el corpus completo.

### Problemas frecuentes

| Síntoma | Causa |
|---|---|
| `API key not valid. Please pass a valid API key.` | La clave no está definida o no se cargó: falta `load_dotenv()` antes de leerla, o el nombre de la variable no coincide |
| `ModuleNotFoundError: No module named 'langchain_google_genai'` | Falta `pip install langchain-google-genai`, y agregarlo a `requirements.txt` |
| `429` / `RESOURCE_EXHAUSTED` | Límite de peticiones por minuto. Espera un minuto; no lo ejecutes en bucle |
| `RuntimeError: ... unsupported version of sqlite3` | El sqlite3 del sistema es anterior a 3.35. Aplica el parche de `pysqlite3-binary` |

---

## 3. Lección 2: dos estrategias de chunking

Todo el código de esta lección **corre local, sin llamar a ningún modelo ni gastar tokens**. Los bloques van en un mismo archivo, `test_chunking.py`, en orden, porque comparten la variable `texto`.

Comprobación previa:

```bash
python -c "import langchain_text_splitters; print('OK')"
```

### El texto de prueba: tres ideas en tres párrafos

```python
texto = (
    "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente "
    "entre intento e intento.\n\n"
    "Los errores de autenticacion nunca se reintentan: fallan de inmediato con un "
    "ValueError, sin ninguna espera.\n\n"
    "El costo de cada llamada se acumula en una variable de sesion mientras el "
    "programa sigue corriendo."
)
```

### Estrategia 1: tamaño fijo

```python
from langchain_text_splitters import CharacterTextSplitter

splitter_fijo = CharacterTextSplitter(separator="", chunk_size=110, chunk_overlap=0)
chunks_fijo = splitter_fijo.split_text(texto)

for i, chunk in enumerate(chunks_fijo):
    print(f"--- chunk {i} ({len(chunk)} caracteres) ---")
    print(chunk)
```

```
--- chunk 0 (110 caracteres) ---
El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente entre intento e intento.

Los er
--- chunk 1 (110 caracteres) ---
rores de autenticacion nunca se reintentan: fallan de inmediato con un ValueError, sin ninguna espera.

El cos
--- chunk 2 (93 caracteres) ---
to de cada llamada se acumula en una variable de sesion mientras el programa sigue corriendo.
```

Con `separator=""` corta **exactamente cada 110 caracteres**, sin mirar el contenido: parte "Los errores" en "Los er" + "rores", y mete el comienzo de una idea al final del chunk de otra. **No es un error del código**: es exactamente lo que se le pidió.

### Estrategia 2: recursiva

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter_recursivo = RecursiveCharacterTextSplitter(chunk_size=110, chunk_overlap=20)
chunks_recursivo = splitter_recursivo.split_text(texto)

for i, chunk in enumerate(chunks_recursivo):
    print(f"--- chunk {i} ({len(chunk)} caracteres) ---")
    print(chunk)
```

```
--- chunk 0 (102 caracteres) ---
El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente entre intento e intento.
--- chunk 1 (108 caracteres) ---
Los errores de autenticacion nunca se reintentan: fallan de inmediato con un ValueError, sin ninguna espera.
--- chunk 2 (99 caracteres) ---
El costo de cada llamada se acumula en una variable de sesion mientras el programa sigue corriendo.
```

Prueba los separadores **en orden de preferencia**: `"\n\n"` (párrafo) → `"\n"` (línea) → `" "` (palabra) → cualquier carácter. Solo baja al siguiente si un trozo sigue siendo más grande que `chunk_size`. Aquí cada párrafo cabía en 110, así que quedó **un chunk por idea**.

### Qué hace `chunk_overlap`

En el ejemplo, `chunk_overlap=20` **no agregó nada**, porque no hubo que partir ningún párrafo. El overlap solo actúa cuando un trozo es demasiado grande y se divide: cada pieza repite los últimos caracteres de la anterior, para no perder una idea que cruza justo el corte.

### El tamaño importa, en los dos sentidos

| Problema | Consecuencia |
|---|---|
| 🔴 Chunk demasiado pequeño | Pierde contexto: una frase suelta sin la oración que le daba sentido |
| 🟡 Chunk demasiado grande | Vuelve a mezclar temas. El embedding queda "a medio camino" entre ambos y no representa bien a ninguno |

**Punto de partida para el corpus de la unidad:** unos pocos cientos de caracteres de `chunk_size`, con un `chunk_overlap` de alrededor del 15-20%. Se ajusta si la recuperación sale mal en el Bloque 27.

### Resumen

| Criterio | Tamaño fijo (`CharacterTextSplitter`) | Recursivo (`RecursiveCharacterTextSplitter`) |
|---|---|---|
| Ventaja | Simple y predecible: chunks de largo casi igual | Respeta párrafos y oraciones: cada chunk conserva una idea |
| Desventaja | Corta palabras e ideas y mezcla temas | Chunks de tamaños distintos (102, 108 y 99) |
| Cuándo conviene | Texto sin estructura, o cuando necesitas largo uniforme | Documentación con párrafos, como el corpus de la unidad |

### Problemas frecuentes

| Síntoma | Causa |
|---|---|
| `ModuleNotFoundError: No module named 'langchain_text_splitters'` | Falta `pip install langchain-text-splitters` |
| `ValueError: Got a larger chunk overlap (200) than chunk size (100)` | `chunk_overlap` igual o mayor que `chunk_size`. La referencia usa 20 sobre 110 |
| Chunks casi vacíos o de 1-2 caracteres | Argumentos invertidos o `chunk_size` demasiado chico. Imprime siempre `len(chunk)` |

---

## 4. Lección 3: la actividad práctica

### Qué se pide

Un script, por ejemplo `indexar_corpus.py`, que indexe un corpus propio y lo deje persistido en disco.

| # | Pieza | Qué exige |
|---|---|---|
| 1 | 📚 Corpus propio | **Al menos 5 documentos cortos, relacionados entre sí**, por ejemplo extractos de la documentación de tu miniaplicación. No párrafos genéricos sin relación |
| 2 | 🧩 Chunking | Con el splitter que elijas, **antes** de calcular embeddings, y elegido con criterio |
| 3 | 🔢 Embeddings reales | Con `GoogleGenerativeAIEmbeddings`, uno por chunk. Nada simulado |
| 4 | 💾 Persistencia | En una carpeta del repo, por ejemplo `vectorstore/`, para que consultar después **no re-indexe** |

La actividad gasta tokens reales: **una llamada de embeddings por cada chunk**.

### Construir el índice

```python
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

corpus = [
    "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente.",
    "Los errores de autenticacion nunca se reintentan: fallan de inmediato con un "
    "ValueError.",
    "El costo de cada llamada se calcula a partir de totalTokenCount y la tarifa "
    "vigente por cada 1000 tokens.",
    "El agente de la Unidad 2.4 decide por si mismo que herramienta usar, segun la "
    "descripcion de cada una.",
    "Las pruebas unitarias del cliente usan mocks, de forma que la suite completa "
    "corre en menos de un segundo.",
]

splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=30)
chunks = splitter.create_documents(corpus)

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory="vectorstore/",
)

print(f"Indexados {len(chunks)} chunks en vectorstore/")
```

```
Indexados 5 chunks en vectorstore/
```

- **`create_documents`** parte los textos y envuelve cada chunk en un `Document`, que es lo que espera `from_documents`. El `import Document` del ejemplo no se usa.
- **`Chroma.from_documents`** calcula el embedding de cada chunk y los guarda, todo en una llamada. **No parte el texto**: el chunking ya lo hizo el splitter.
- **5 documentos dan 5 chunks** porque todos miden menos de 200 caracteres. Con documentos más largos habrá más chunks que documentos, y es normal.

### Confirmar que quedó persistido

La prueba no es que el script corra sin error, sino que **otro script, después, se reconecte sin recalcular nada**:

```python
vectorstore_recargado = Chroma(
    persist_directory="vectorstore/",
    embedding_function=embeddings,
)
print(vectorstore_recargado._collection.count())
```

```
5
```

`embedding_function` se pasa igual, porque se usará para convertir las **preguntas** en vectores en el Bloque 26. Reconectarse no llama a la API.

### Cómo se prueba

1. **Corre la indexación una vez** y confirma que `vectorstore/` existe y no está vacía.
2. **En un intérprete nuevo**, reconéctate y confirma que `count()` da el número de chunks esperado, sin llamar a `from_documents`.
3. **Agrega `vectorstore/` a `.gitignore`**: es contenido generado, que se reconstruye corriendo el script.

### Entrega

```gitignore
.venv/
.env
vectorstore/
```

```bash
git add indexar_corpus.py requirements.txt .gitignore
git commit -m "agrega indexación del corpus con chunking, embeddings y persistencia en Chroma"
git push
```

| Archivo | ¿Se versiona? | Por qué |
|---|---|---|
| `indexar_corpus.py` | ✅ | Código fuente |
| `requirements.txt` | ✅ | Para recrear el entorno (`pip freeze > requirements.txt` con el entorno activo) |
| `.gitignore` | ✅ | Excluye `vectorstore/`, `.env` y `.venv/` |
| `vectorstore/` | ❌ | Regenerable, binario y puede crecer mucho |

### Problemas frecuentes

| Síntoma | Causa |
|---|---|
| `API key not valid` a mitad de la indexación | El proceso se corta y **no guarda progreso parcial**. Corrige la clave y vuelve a correr desde cero |
| `429 RESOURCE_EXHAUSTED` a mitad de la indexación | El modelo de embeddings también tiene límite por minuto en el tier gratuito. Espera y vuelve a correr |
| `count()` devuelve `0` | `persist_directory` distinto entre los dos scripts, o se reconectó antes de indexar |

### Errores frecuentes

- **Re-indexar en cada consulta.** Si el script de consulta del próximo bloque vuelve a llamar a `from_documents` en vez de `Chroma(persist_directory=...)`, recalcula embeddings que ya existían y gasta llamadas sin necesidad.
- **Versionar `vectorstore/`.** Infla el repositorio con binarios regenerables.
- **Indexar documentos completos sin chunking.** El código corre, pero no practica lo que pide la unidad.

---

## 5. Inconsistencias del material

- **Correr `indexar_corpus.py` dos veces duplica el índice.** El curso no lo menciona. `from_documents` con un `persist_directory` que ya existe **agrega** los chunks otra vez, con ids nuevos: `count()` pasa de 5 a 10, y cada pregunta del Bloque 26 recuperará duplicados. Para re-indexar desde cero, borra la carpeta antes (`rm -rf vectorstore/`), o pasa ids fijos con `ids=[...]`.
- **El nombre de la colección también tiene que coincidir.** El ejemplo de la lección 1 usa `collection_name="ejemplo_rag"` en `./chroma_db`. La actividad no pasa ninguno, así que Chroma usa `"langchain"`. Si reconectas con un `collection_name` distinto al de la indexación, `count()` da `0` aunque `persist_directory` sea el mismo, y la tabla de problemas solo menciona la carpeta.
- **`_collection.count()` es un atributo privado** de `langchain_chroma` (empieza con `_`). Sirve para verificar, pero puede cambiar entre versiones. Para el código de verdad, el Bloque 26 usará la búsqueda pública.
- **La clave se configura de dos formas distintas.** La lección 1 la lee de `.env` con `load_dotenv()`. La lección 3 propone `export` en la terminal y no llama a `load_dotenv()`. Si tu clave está solo en `.env`, el script de la actividad tal cual **no la encuentra**: agrega `load_dotenv()`.
- **El ejemplo para Windows CMD guarda las comillas dentro del valor.** `set GEMINI_API_KEY="tu_clave"` deja la clave como `"tu_clave"`, con comillas incluidas, y la API la rechaza. En CMD es `set GEMINI_API_KEY=tu_clave`.
- **La lección 3 dice "consulta la nota inicial" sobre Python 3.10**, pero esa nota no existe en la página.
- **Versiones viejas en el resultado esperado.** El `pip install` muestra `chromadb-0.5.x langchain-chroma-0.1.x`. Hoy se instalan `chromadb 1.5.9` y `langchain-chroma 1.1.0`, y la API usada en la clase sigue igual.
- **La lección 3 dice que `from_documents` "parte" el texto.** Es incorrecto: solo calcula los embeddings y guarda. El chunking lo hace el splitter antes.
- **Numeración de bloques errada en la navegación.** La lección 1 anuncia "Siguiente lección: Bloque 23 · Comparación de estrategias de chunking", y es el Bloque 24. La lección 1 atribuye `buscar_en_documentacion` al "Bloque 20", aunque en el mismo párrafo dice que es la herramienta del agente de la Unidad 2.4.
- **Frase truncada en la lección 3:** "listo para que la Unidad lo consulte" (falta el resto).
- **El corpus de ejemplo va sin tildes** ("autenticacion", "segun"). No afecta los embeddings, pero en un corpus propio en español conviene escribirlo bien.

---

## 6. Cómo aplicarlo a este repositorio

### En `main` (ejercicios del curso)

**1. Tu clave se llama `API_KEY`, no `GEMINI_API_KEY`.** Es lo primero que va a fallar. Tu `.env` define `API_KEY` y tus scripts la leen con `os.getenv("API_KEY")`. El conector de LangChain busca `GOOGLE_API_KEY` o `GEMINI_API_KEY` por su cuenta, así que con tu `.env` actual:
- La verificación `if not os.environ.get("GEMINI_API_KEY")` de la lección 1 termina el script con "Falta GEMINI_API_KEY".
- `GoogleGenerativeAIEmbeddings(model=...)` sin clave falla.

Lo más simple es pasarla explícita, igual que ya haces con `ChatGoogleGenerativeAI` en `src/agente_con_memoria.py`:

```python
load_dotenv()
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    raise SystemExit('Falta API_KEY. Defínela en tu archivo ".env" y vuelve a ejecutar.')

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001", api_key=API_KEY)
```

`api_key` es un alias válido del parámetro `google_api_key` en `langchain-google-genai 4.4.2`, la versión que tienes instalada.

**2. Instalar Chroma.** No está en el `venv`. Lo comprobé con una instalación en seco (`pip install --dry-run`) sobre tu Python 3.14.2 en macOS arm64: resuelve `chromadb 1.5.9`, `langchain-chroma 1.1.0` y `onnxruntime 1.31.1`, todos con wheels precompiladas, unos 63 paquetes en total. **No lo instalé.** Cuando lo hagas:

```bash
venv/bin/pip install langchain-chroma chromadb
venv/bin/pip freeze > requirements.txt
```

`pip freeze` va a sumar unas 60 líneas a tu `requirements.txt`, que hoy tiene versiones fijas. Revisa el diff antes de commitear. El parche de sqlite3 no debería hacer falta en macOS.

**3. `.gitignore`.** Ya tiene `venv/`, `.venv/` y `.env`. **Falta `vectorstore/`**, que es el tercer escenario de "Cómo se prueba". De paso, falta también `*.jsonl` (de `trazas_agente.jsonl`, Bloque 23).

**4. Qué corpus usar.** El curso pide documentos **relacionados entre sí** y sugiere la documentación de tu propia miniaplicación. Tienes dos opciones naturales:
- **Los trámites del asistente**: las entradas de `TRAMITES` en `src/agente_con_memoria.py`, ampliadas a 5 o más textos cortos (Fonasa, Registro Social de Hogares, etc.). Es la opción que más sentido tiene, porque es justo lo que el Bloque 26 va a reemplazar: `consultar_tramite` hoy busca por coincidencia literal, el mismo límite que describe la lección 1.
- **La documentación técnica de tu repo** (`cliente.py`, reintentos, costo, pruebas, agentes), igual que el ejemplo del curso.

En ambos casos, **sin RUT ni datos personales en el corpus**. Si los textos son normativa o información pública, escribe la fuente al lado de cada documento: el Bloque 26 pide que la respuesta **cite su fuente**, y eso se resuelve más fácil si cada `Document` ya trae `metadata={"fuente": ...}`. `create_documents(textos, metadatas=[...])` lo permite.

**5. Nombre del script.** Siguiendo el estilo de `src/`, sería `src/indexar_corpus.py`. Recuerda **borrar `vectorstore/` antes de volver a indexar**, para no duplicar los chunks.

### En `proyecto_asistente_social` (la aplicación)

Aquí RAG **sí aplica directamente**, a diferencia de los agentes. `app/peticiones.py` ya enruta a un camino `normativa`, que hoy es la cadena de tres pasos de `app/cadenas.py` y responde sin ningún corpus recuperado. Con RAG, ese camino respondería con los fragmentos de normativa que tú indexaste, y desde el Bloque 26 citando la fuente. Encaja con la regla que ya tiene el archivo: "los respaldos nunca redactan normativa […] eso sería inventar beneficios".

Para la capa de la app conviene separar:
- **Un script de indexación** que se corre aparte, cuando cambia la normativa.
- **El código de consulta**, que solo se reconecta con `Chroma(persist_directory=...)`.

Así, la app no re-indexa al arrancar, que es el primer error frecuente de la lección 3.
