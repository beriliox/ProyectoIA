# Bloque 27: evaluación de la recuperación con precisión y exhaustividad

Clase del 16 de noviembre de 2026. Esta guía explica el Bloque 27 del curso (Módulo 2, "Evaluación de la recuperación: precisión y exhaustividad"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | ¿Tu RAG recupera bien? Precisión y exhaustividad, medidas | [20429](https://learning-pro.skillnest.com/mod/page/view.php?id=20429) |
| 2 | Cómo evaluar si el flujo RAG recupera lo pertinente | [20430](https://learning-pro.skillnest.com/mod/page/view.php?id=20430) |
| 3 | La recuperación de tu flujo RAG, ya evaluada con métricas [Actividad] | [20431](https://learning-pro.skillnest.com/mod/page/view.php?id=20431) |

**Este bloque sí tiene entrega:** `evaluacion_recuperacion.py` y `resultados_evaluacion.txt`, con su commit. **Depende del Bloque 26:** necesita el índice reindexado con ids explícitos. El siguiente es el Bloque 28, que mide la latencia y el costo del flujo RAG completo.

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

Hasta el Bloque 26 la recuperación se evaluaba **a simple vista**: correr una pregunta y mirar si los chunks "parecían razonables". Eso detecta errores obvios, pero no dice si un cambio de `chunk_size` o de `k` mejoró o empeoró las cosas, ni avisa cuando un cambio rompe en silencio la mitad de los casos. Este bloque reemplaza el "a ojo" por dos números.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Las métricas sobre un caso | `precision_at_k`, `recall_at_k`, el trade-off de `k` y F1 |
| 2 | Un conjunto de evaluación | Cómo etiquetar sin sesgo, promedios, y casos borde que no se caen |
| 3 | Actividad: tu retriever real | 8 a 15 preguntas propias, corrida real y registro en `resultados_evaluacion.txt` |

**Todo se calcula sobre ids, no sobre textos.** Por eso este bloque necesita los ids explícitos que pidió el Bloque 26.

---

## 2. Lección 1: precisión y exhaustividad

Esta lección es Python puro: no usa librerías ni API.

### Las dos métricas

```python
def precision_at_k(ids_recuperados, ids_relevantes):
    """Fraccion de los ids recuperados que de verdad son relevantes."""
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_recuperados)


def recall_at_k(ids_recuperados, ids_relevantes):
    """Fraccion de los ids relevantes que efectivamente se recuperaron."""
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_relevantes)
```

| Métrica | Pregunta que responde | Si sale baja |
|---|---|---|
| **Precisión@k** | De lo que recuperé, ¿cuánto sirve? | El modelo recibe ruido y puede usarlo por error |
| **Recall@k** (exhaustividad) | De lo que sirve, ¿cuánto recuperé? | **Más grave:** si el chunk que responde no llegó, ningún prompt lo compensa |

### Un caso con números

Corpus de 5 documentos (`doc0` a `doc4`, un chunk cada uno). Pregunta: "¿qué hace el cliente si una llamada tarda demasiado?". Una persona etiquetó que solo `doc0` (reintentos ante `TimeoutError`) es relevante.

```python
ids_relevantes = {"doc0"}
ids_recuperados = ["doc2", "doc0", "doc4"]   # lo que devolvió el retriever con k=3

print("precision@3:", precision_at_k(ids_recuperados, ids_relevantes))   # 0.3333333333333333
print("recall@3:", recall_at_k(ids_recuperados, ids_relevantes))         # 1.0
```

Con un solo relevante, basta que aparezca una vez para que el recall sea 1.0. Pero la precisión queda en 1 de 3, porque los otros dos puestos los ocupa ruido.

### El trade-off de `k`

Sobre un ranking fijo `["doc2", "doc4", "doc0", "doc1", "doc3"]`:

```
k=1: precision=0.000  recall=0.000  recuperados=['doc2']
k=2: precision=0.000  recall=0.000  recuperados=['doc2', 'doc4']
k=3: precision=0.333  recall=1.000  recuperados=['doc2', 'doc4', 'doc0']
k=4: precision=0.250  recall=1.000  recuperados=['doc2', 'doc4', 'doc0', 'doc1']
k=5: precision=0.200  recall=1.000  recuperados=['doc2', 'doc4', 'doc0', 'doc1', 'doc3']
```

**Subir `k` casi siempre sube el recall y casi siempre baja la precisión.** Desde `k=3` el recall ya no puede subir más, pero cada puesto extra suma un chunk irrelevante. Subir `k` "por si acaso" tiene costo.

### F1: un solo número para comparar configuraciones

```python
def f1(precision, recall):
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)
```

```
k=1: F1=0.000
k=2: F1=0.000
k=3: F1=0.500
k=4: F1=0.400
k=5: F1=0.333
```

F1 es la **media armónica**: castiga fuerte si cualquiera de las dos métricas es baja, a diferencia de un promedio simple. Aquí el máximo está en `k=3`, el `k` más chico que ya logra recall perfecto. Esa es su lectura general: el mejor equilibrio, no el `k` más alto ni el más bajo.

### Problemas frecuentes

- **`ZeroDivisionError` en `recall_at_k`:** `ids_relevantes` está vacío. La lección 2 lo resuelve.
- **La precisión da 0 aunque el chunk correcto volvió:** estás comparando textos en vez de ids, y una diferencia de espacios o mayúsculas rompe la igualdad.

---

## 3. Lección 2: un conjunto de evaluación

Un caso dice si **una** pregunta salió bien. Para saber si la recuperación funciona **en general**, hace falta un conjunto de preguntas etiquetadas de antemano.

### Cómo etiquetar sin engañarte

1. **Relevante de verdad:** el chunk, solo, le basta a una persona para responder la pregunta o una parte central de ella. Compartir una palabra no basta.
2. **Etiqueta antes de ver qué devuelve el retriever.** Ajustar las etiquetas mirando el resultado no mide la recuperación: mide tu sesgo de confirmación.
3. **Una pregunta puede tener varios relevantes, o ninguno.** Incluye preguntas que el corpus no responde: un buen RAG dice "no lo sé".

### El conjunto

```python
casos_evaluacion = [
    {"pregunta": "que hace el cliente si una llamada tarda demasiado", "ids_relevantes": {"doc0"}},
    {"pregunta": "que pasa si la clave de api es invalida",            "ids_relevantes": {"doc1"}},
    {"pregunta": "como se calcula el costo de una llamada",            "ids_relevantes": {"doc2"}},
    {"pregunta": "como decide el agente que herramienta usar",         "ids_relevantes": {"doc3"}},
]
```

- **Es una lista de diccionarios.** `ids_relevantes` es un **conjunto** (`{"doc0"}`), no un texto (`"doc0"`). Con un texto, `in` busca subcadenas y da resultados raros.
- **Cuatro casos sirven para practicar.** Para un corpus real, el curso sugiere entre 15 y 30 preguntas que cubran distintas zonas, no solo las fáciles.

### Métricas que no se caen

```python
def precision_at_k(ids_recuperados: list[str], ids_relevantes: set[str]) -> float:
    """Devuelve 0.0 si el retriever no devolvio ningun id."""
    if not ids_recuperados:
        return 0.0
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_recuperados)


def recall_at_k(ids_recuperados: list[str], ids_relevantes: set[str]) -> float | None:
    """Devuelve None si el caso no tiene ids relevantes (no hay nada que recuperar)."""
    if not ids_relevantes:
        return None
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_relevantes)


def promediar(valores) -> float:
    """Promedio que ignora los None y evita dividir por cero."""
    validos = [v for v in valores if v is not None]
    return sum(validos) / len(validos) if validos else 0.0
```

- **Sin recuperados:** la precisión es `0.0`.
- **Sin relevantes:** el recall es `None` ("no definido"), y `promediar` lo ignora para no distorsionar el promedio.

### La función de evaluación

```python
def evaluar_recuperacion(retriever, casos, k=3):
    """Corre cada caso contra el retriever real y promedia precision y recall."""
    resultados = []
    for caso in casos:
        chunks = retriever.invoke(caso["pregunta"])
        ids_recuperados = [c.id for c in chunks][:k]
        p = precision_at_k(ids_recuperados, caso["ids_relevantes"])
        r = recall_at_k(ids_recuperados, caso["ids_relevantes"])
        resultados.append({"pregunta": caso["pregunta"], "precision": p, "recall": r})

    precision_promedio = promediar(x["precision"] for x in resultados)
    recall_promedio = promediar(x["recall"] for x in resultados)
    return resultados, precision_promedio, recall_promedio
```

**`c.id` es el id con que se indexó el chunk.** Si se indexó sin ids explícitos, Chroma asignó UUID aleatorios, nunca coinciden con tus etiquetas, y todo da 0.

### Verificar la lógica sin API

La lección reemplaza `retriever.invoke` por resultados fijos para comprobar la agregación sin gastar cuota:

```
{'pregunta': 'que hace el cliente si una llamada tarda', 'precision': 0.333, 'recall': 1.0}
{'pregunta': 'que pasa si la clave de api es invalida', 'precision': 0.0, 'recall': 0.0}
{'pregunta': 'como se calcula el costo de una llamada', 'precision': 0.333, 'recall': 1.0}
{'pregunta': 'como decide el agente que herramienta us', 'precision': 0.333, 'recall': 1.0}
precision promedio: 0.25
recall promedio: 0.75
```

**El valor está en la línea, no en el promedio.** El segundo caso sale en cero y señala exactamente qué pregunta falla. Esa es la diferencia entre una métrica que sirve para depurar y una que solo sirve para reportar.

### Posibles errores

| Síntoma | Causa probable | Solución |
|---|---|---|
| Precisión 0.0 sin error | El retriever devolvió una lista vacía | Revisa `persist_directory` y `._collection.count()` |
| Recall `None` en un caso | Ese caso no tiene `ids_relevantes` | Esperado si la pregunta no tiene respuesta; si no, revisa el etiquetado |
| Todo en 0 | Los ids del índice no coinciden con tus etiquetas | Imprime `[c.id for c in chunks]` y reindexa con ids explícitos |
| Resultados raros con un solo id | `ids_relevantes` es un texto y no un conjunto | Escribe siempre `{"doc0"}` |
| Los ids existen pero no coinciden | Formatos distintos: `0` contra `"doc0"`, `"Doc0"` contra `"doc0"`, espacios | Normaliza los ids antes de evaluar |
| `KeyError` en la versión simulada | La pregunta escrita dos veces no es idéntica | En el código real no pasa: se usa la misma variable |

---

## 4. Lección 3: la actividad

Arma tu propio conjunto, córrelo contra tu retriever **real** y deja un registro para comparar la próxima vez que cambies algo.

### Paso 1: el conjunto de evaluación

Escribe **entre 8 y 15 preguntas** sobre tu corpus, con los ids relevantes etiquetados leyendo el corpus, no el retriever. Para saber qué ids tiene tu índice:

```python
print(vectorstore.get()["ids"])
```

### Paso 2: la evaluación completa

Usa las métricas de la lección 2, `evaluar_recuperacion` y una constante `K` compartida:

```python
K = 3  # cuantos chunks recupera el retriever y cuantos evalua la funcion

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vectorstore = Chroma(persist_directory="vectorstore/", embedding_function=embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": K})

resultados, precision_promedio, recall_promedio = evaluar_recuperacion(retriever, casos_evaluacion, k=K)

for r in resultados:
    recall_txt = "n/a" if r["recall"] is None else f"{r['recall']:.2f}"
    print(f"{r['precision']:.2f}  {recall_txt}  {r['pregunta']}")
print(f"\npromedio -> precision: {precision_promedio:.3f}  recall: {recall_promedio:.3f}")
```

**Lo que debe cumplirse siempre:**

- **Cada precisión y recall queda entre 0.0 y 1.0.** Un valor fuera de rango indica un error en cómo armaste los ids, no en las fórmulas.
- **Un caso con recall 0.0 se revisa primero**, antes de mirar el promedio.
- **Con un solo relevante por pregunta, el recall promedio no debería ser menor que la precisión promedio.** Si pasa, revisa que `K` sea el mismo en `as_retriever` y en `evaluar_recuperacion`.

### Paso 3: guardar el resultado

```python
from datetime import date

with open("resultados_evaluacion.txt", "w", encoding="utf-8") as archivo:
    archivo.write(f"Fecha: {date.today()}\n")
    archivo.write(f"Configuracion: k={K}, chunk_size=200, chunk_overlap=30\n\n")
    for r in resultados:
        recall_txt = "n/a" if r["recall"] is None else f"{r['recall']:.2f}"
        archivo.write(f"{r['precision']:.2f}  {recall_txt}  {r['pregunta']}\n")
    archivo.write(f"\npromedio -> precision: {precision_promedio:.3f}  recall: {recall_promedio:.3f}\n")
```

**Cada cambio en la indexación o el retriever merece una corrida nueva, en un archivo nuevo** (con la fecha en el nombre), sin sobrescribir el anterior. Sin una corrida anterior guardada, no hay con qué comparar.

### Cómo se prueba

1. **Dos corridas seguidas sin cambios dan números idénticos.** La recuperación sobre un índice que no cambió es determinista.
2. **Con `K=5` en vez de 3** aparece el trade-off: recall igual o mayor, precisión igual o menor.
3. **El resultado queda en `resultados_evaluacion.txt`** con el formato del paso 3.

### Entrega

```bash
git add evaluacion_recuperacion.py resultados_evaluacion.txt
git commit -m "agrega evaluación de precisión y recall de la recuperación"
git push
```

### Errores frecuentes

- **Etiquetar después de correr el retriever**, ajustando hasta que dé bien. Invalida toda la evaluación.
- **Un conjunto de 2 o 3 preguntas fáciles.** Da números altos que no dicen nada de los casos difíciles.
- **Correr una sola vez.** El valor está en comparar corridas.
- **Confundir recuperación con generación.** Un recall alto garantiza que el chunk correcto llegó al contexto, no que el modelo lo haya usado bien al redactar.

---

## 5. Inconsistencias del material

Revisadas en local con las versiones instaladas en este repo.

1. **Los dos scripts completos no corren si se copian tal cual.** Mezclan tabulaciones y espacios (como `con_reintentos` en el Bloque 25) y dan `TabError: inconsistent use of tabs and spaces`. En esta guía están reindentados. Con la indentación corregida, todas las salidas coinciden exactamente con las del curso.
2. **Sin ids explícitos, el curso dice que `c.id` da `AttributeError` o `None`.** Con las versiones actuales no pasa ninguna de las dos cosas: `c.id` trae el UUID aleatorio que asignó Chroma. La evaluación no falla, simplemente da 0 en todo, sin ningún aviso. Es más difícil de detectar de lo que sugiere el curso.
3. **Otra vez sin `collection_name`.** `Chroma(persist_directory="vectorstore/", ...)` abre la colección por defecto `langchain`. Con una colección propia, la evaluación da 0 en todo porque recupera de una colección vacía, y además la crea dentro del índice.
4. **Los casos sin respuesta no se miden con estas métricas.** El curso dice que un buen RAG dice "no lo sé" y "eso también se puede medir", pero con `ids_relevantes` vacío el recall es `None` y la precisión siempre es 0, porque el retriever siempre devuelve `k` chunks. Ese caso baja la precisión promedio sin decir nada útil. Saber si el sistema admite que no sabe es una evaluación de la **generación**, no de la recuperación.
5. **Cantidad de preguntas:** la lección 2 recomienda 15 a 30 y la actividad pide 8 a 15.
6. **La línea de configuración de `resultados_evaluacion.txt` está escrita a mano** (`chunk_size=200, chunk_overlap=30`) y no se lee de la indexación. El curso lo advierte, pero es fácil que quede desactualizada. Además, abrir el archivo con `"w"` sobrescribe la corrida anterior, justo lo que el curso pide no hacer.
7. **Referencias a "la lección 9"** para la actividad de reindexar con ids. Corresponde a la actividad del Bloque 26.
8. **La lección 2 trunca la pregunta a 40 caracteres** en los resultados. Con preguntas reales que empiezan igual, dos líneas pueden quedar indistinguibles.

---

## 6. Cómo aplicarlo a este repositorio

### Estado actual

- **El Bloque 24 está hecho y commiteado:** `src/indexar_corpus.py`, colección `asistente_social`, 8 documentos, **10 chunks** con metadata `fuente`.
- **El Bloque 26 está pendiente.** No existe `src/recuperacion.py`, y el índice tiene **ids aleatorios (UUID)**. Sin ids explícitos, esta evaluación da 0 en todo (inconsistencia 2). **Hay que hacer primero los ids del Bloque 26.**

### Ids por chunk

Dos de tus documentos se parten en 2 chunks: la nota del hogar y la solicitud al RSH. Por eso los ids deben ser por chunk y no por documento. Una propuesta legible:

| Documento | Chunks | Ids sugeridos |
|---|---|---|
| Trámite Fonasa (F01) | 1 | `fonasa-0` |
| Trámite RSH (R01) | 1 | `rsh-0` |
| Ingreso por integrante | 1 | `ingreso-0` |
| Nota del hogar | 2 | `nota-0`, `nota-1` |
| Solicitud al RSH | 2 | `solicitud-0`, `solicitud-1` |
| Privacidad y traza | 1 | `privacidad-0` |
| Reintentos | 1 | `reintentos-0` |
| Costo por llamada | 1 | `costo-0` |

Comprobado con el splitter actual (300/45). La nota se corta en "...ni datos" | "La nota no puede contener RUT ni datos personales.", y la solicitud en "...Requiere aprobación humana en" | "del hogar. Requiere aprobación humana en consola...". Si cambias `chunk_size`, cambian los cortes y hay que revisar los ids y las etiquetas.

### Conjunto de evaluación sugerido

Etiquetado leyendo el corpus, antes de correr nada. Se incluyen paráfrasis que no comparten palabras con el chunk, que es justo lo que la búsqueda semántica debe resolver:

| Pregunta | Ids relevantes |
|---|---|
| ¿Dónde actualizo mi tramo de Fonasa? | `fonasa-0` |
| ¿En qué sitio actualizo los datos de mi hogar en el registro social? | `rsh-0` |
| Somos cinco en la casa, ¿cómo se saca lo que gana cada uno? | `ingreso-0` |
| ¿El asistente me dice en qué tramo quedo? | `ingreso-0`, `privacidad-0` |
| ¿Puedo corregir algo que anoté sobre mi familia? | `nota-0` |
| ¿Puedo poner mi RUT en una nota? | `nota-0`, `nota-1`, `privacidad-0` |
| ¿Quién tiene que autorizar el envío de una solicitud? | `solicitud-0`, `solicitud-1` |
| ¿Puedo mandar dos veces la misma solicitud? | `solicitud-1` |
| ¿Qué pasa si el servicio se demora en contestar? | `reintentos-0` |
| ¿Cuánto cuesta cada consulta al modelo? | `costo-0` |
| ¿Queda registro de lo que pregunto? | `privacidad-0` |
| ¿Cuál es el monto del bono de invierno? | ninguno (`set()`) |

Las etiquetas están revisadas contra el texto real de cada chunk. La última pregunta tiene recall `n/a` y precisión 0 por diseño (inconsistencia 4): sirve para la prueba de generación del Bloque 26, no para esta métrica.

### Ajustes al código del curso

- **`collection_name="asistente_social"`** en `Chroma(...)` (inconsistencia 3).
- **`api_key=API_KEY`** en `GoogleGenerativeAIEmbeddings`, porque tu `.env` usa `API_KEY`.
- **Configuración real en el registro:** `k={K}, chunk_size=300, chunk_overlap=45`.
- **Un archivo por corrida**, por ejemplo `docs/resultados_evaluacion_2026-11-16.txt`, para no sobrescribir la anterior.

### Entrega

```bash
git add src/evaluacion_recuperacion.py docs/resultados_evaluacion_*.txt
```

Con 12 preguntas y `K=3`, la evaluación hace 12 llamadas de embeddings por corrida. Si aparece un 429, espera un minuto y vuelve a correr; no lo pongas en un bucle.
