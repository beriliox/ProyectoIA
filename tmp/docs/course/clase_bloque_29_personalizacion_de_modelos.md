# Bloque 29: laboratorio guiado de personalización de modelos

Clase del 19 de noviembre de 2026. Esta guía explica el Bloque 29 del curso (Módulo 2, "Laboratorio guiado de personalización de modelos"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | RAG, fine-tuning, PEFT y soft-prompting: cuándo usar cada uno | [20435](https://learning-pro.skillnest.com/mod/page/view.php?id=20435) |
| 2 | Laboratorio guiado de personalización sobre dataset preparado | [20436](https://learning-pro.skillnest.com/mod/page/view.php?id=20436) |
| 3 | Ejecuta el laboratorio guiado de personalización [Actividad práctica] | [20437](https://learning-pro.skillnest.com/mod/page/view.php?id=20437) |

**Este bloque sí tiene entrega:** `dataset_tuning.py` (dataset, balance y validación), con su commit. **Abre la Unidad 2.6.** No hace falta enviar un trabajo de tuning real: preparar y validar el dataset no llama a la API ni genera costo. El siguiente es el Bloque 30, que mide cuánto cuesta personalizar.

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

Toda la Unidad 2.5 construyó una sola técnica de personalización: RAG. Este bloque la ubica junto a las otras tres y practica la que resuelve un problema distinto: **comportamiento consistente**, no información faltante.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Las cuatro técnicas y cuándo usar cada una | `TuningMode`, `AdapterSize` y los campos de `CreateTuningJobConfig` en el SDK real |
| 2 | Un dataset de PEFT, validado | `TuningExample`, `validar_dataset`, `chequear_balance`, estados de un trabajo asíncrono |
| 3 | Actividad: tu propio dataset | Al menos 10 ejemplos de tu proyecto, balance y validación en `dataset_tuning.py` |

**La pregunta que decide todo:** ¿al modelo le falta información, o su comportamiento (formato, estilo, clasificación) no es consistente? Lo primero es RAG; lo segundo, fine-tuning o PEFT.

---

## 2. Lección 1: las cuatro técnicas

### Preparación del entorno

```bash
pip install google-genai python-dotenv
```

`.env` con `GEMINI_API_KEY=tu_clave`. El curso da un `verificar_entorno.py` que comprueba las dos cosas sin llamar a la API:

```python
import os
from importlib.metadata import version, PackageNotFoundError

from dotenv import load_dotenv

load_dotenv()

try:
    print("google-genai instalado, versión", version("google-genai"))
except PackageNotFoundError:
    raise SystemExit("Falta la librería. Ejecuta: pip install google-genai python-dotenv")

if os.environ.get("GEMINI_API_KEY"):
    print("GEMINI_API_KEY detectada")
else:
    raise SystemExit('Falta GEMINI_API_KEY. Agrégala al archivo ".env" de tu proyecto.')
```

```text
google-genai instalado, versión 2.24.0
GEMINI_API_KEY detectada
```

En este repo la versión instalada es la 2.30.1.

### Las cuatro técnicas

| Técnica | Qué hace | Qué cambia |
|---|---|---|
| **RAG** | Le da al modelo información externa en cada consulta, sin tocar sus parámetros | Lo que el modelo "sabe" en esa consulta, no lo que "es" |
| **Fine-tuning completo** | Reentrena todos (o casi todos) los parámetros con tu dataset | El modelo mismo, de forma permanente |
| **PEFT** (Parameter-Efficient Fine-Tuning) | Entrena pocos parámetros nuevos (un **adapter**) junto al modelo base congelado | Mismo tipo de resultado que el fine-tuning, a una fracción del costo |
| **Soft-prompting** (prompt tuning) | Entrena vectores continuos (no palabras) que se anteponen a la entrada | La más liviana de las que entrenan algo, y la menos expresiva |

### Así se ve en el SDK

El SDK de Gemini expone fine-tuning completo y PEFT como dos modos del mismo trabajo de tuning:

```python
from google.genai import types

print("Modos de tuning disponibles:")
for modo in types.TuningMode:
    print(" ", modo)

print("Tamanios de adapter disponibles (solo aplica a PEFT):")
for tamanio in types.AdapterSize:
    print(" ", tamanio)
```

```text
Modos de tuning disponibles:
  TuningMode.TUNING_MODE_UNSPECIFIED
  TuningMode.TUNING_MODE_FULL
  TuningMode.TUNING_MODE_PEFT_ADAPTER

Tamanios de adapter disponibles (solo aplica a PEFT):
  AdapterSize.ADAPTER_SIZE_UNSPECIFIED
  AdapterSize.ADAPTER_SIZE_ONE
  AdapterSize.ADAPTER_SIZE_TWO
  AdapterSize.ADAPTER_SIZE_FOUR
  AdapterSize.ADAPTER_SIZE_EIGHT
  AdapterSize.ADAPTER_SIZE_SIXTEEN
  AdapterSize.ADAPTER_SIZE_THIRTY_TWO
```

Comprobado en local: coincide exactamente.

- **`TUNING_MODE_FULL`** es fine-tuning completo; **`TUNING_MODE_PEFT_ADAPTER`** es PEFT.
- **`adapter_size`** es lo que la literatura de PEFT llama el **rank** del adapter. Más alto: más parámetros nuevos, más capacidad y más costo. Más bajo: más liviano y menos expresivo.

### Por qué funciona PEFT

Para enseñarle un comportamiento acotado a un modelo ya entrenado no hace falta tocar lo que ya sabe. Se **congelan** todos sus parámetros y se insertan, en unas pocas capas, pocos parámetros nuevos entrenables: el adapter. En **LoRA** (Low-Rank Adaptation), la técnica más conocida, el adapter suele ser bien menos del 1% de los parámetros, y aun así cambia el comportamiento de forma notoria: no aprende el lenguaje, solo empuja las respuestas hacia un patrón.

Es el mismo trade-off que el `chunk_size` del Bloque 25: **un adapter sobredimensionado para un dataset chico memoriza en vez de generalizar.**

### Qué controla el tiempo y el costo

```python
from google.genai import types

for campo in ["epoch_count", "learning_rate_multiplier", "batch_size"]:
    try:
        descripcion = types.CreateTuningJobConfig.model_fields[campo].description
        print(campo, "->", descripcion)
    except KeyError:
        print(campo, "-> este campo no existe en tu versión del SDK")
```

| Campo | Qué dice el SDK | En la práctica |
|---|---|---|
| `epoch_count` | Pasadas completas sobre el dataset | Aplica siempre. Más épocas: más tiempo y más riesgo de sobreajuste con datasets chicos |
| `learning_rate_multiplier` | Solo modelos 1P (Gemini propios). Excluyente con `learning_rate` | El que corresponde a Gemini |
| `batch_size` | Solo modelos OSS en la plataforma empresarial | **No aplica a Gemini**; configurarlo no tiene efecto |

### Errores comunes con el SDK

| Síntoma | Causa | Qué hacer |
|---|---|---|
| `ModuleNotFoundError: google.genai` | SDK no instalado en el entorno activo | `pip install google-genai` y correr `verificar_entorno.py` |
| `AttributeError` en `TuningMode` o `AdapterSize` | SDK antiguo | `pip install -U google-genai` |
| "este campo no existe" o `KeyError` | Nombre mal escrito (`epochs` en vez de `epoch_count`) | Listar `types.CreateTuningJobConfig.model_fields.keys()` |
| `ValidationError: Extra inputs are not permitted` | Parámetro que la config no define | Comparar contra `model_fields` |
| `ValidationError: Input should be a valid integer` | Tipo equivocado | `epoch_count=3`, sin comillas |
| "Falta GEMINI_API_KEY" | `.env` ausente, en otra carpeta o con otro nombre | Línea exacta `GEMINI_API_KEY=tu_clave` |
| "API key not valid", 401 o 403 | Clave mal copiada, revocada o sin permiso | Generar una nueva y reemplazarla en `.env` |
| `429 RESOURCE_EXHAUSTED` | Cuota agotada | Esperar unos minutos y reintentar |

El curso agrega un clasificador mínimo de errores por el texto del mensaje, para usarlo dentro de un `try-except`:

```python
def explicar_error(error):
    mensaje = str(error)
    if "API key" in mensaje or "401" in mensaje or "403" in mensaje:
        return "Problema de autenticación: revisa GEMINI_API_KEY en tu archivo .env."
    if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
        return "Cuota o límite de peticiones agotado: espera unos minutos y reintenta."
    if "Connection" in mensaje or "timed out" in mensaje:
        return "Problema de conexión: revisa tu internet y vuelve a intentarlo."
    return "Error inesperado: " + mensaje
```

### Combinar técnicas

Las técnicas no compiten, se complementan. Ejemplo del curso: un bot de devoluciones de una tienda.

- **RAG** para el contenido de la política (plazos, condiciones, excepciones), que cambia con el tiempo.
- **PEFT** para que el bot responda siempre con el mismo tono y estructura, y nunca prometa algo que la política no autoriza. Eso es comportamiento, no información.

### El soft-prompting no está en la API

La API gestionada de Gemini solo expone `FULL` y `PEFT_ADAPTER`. El soft-prompting se usa trabajando directo con pesos de modelos abiertos, fuera del alcance del programa. Se enseña para reconocerlo, no para implementarlo.

### Cuándo usar cada una

| Técnica | Cuándo |
|---|---|
| **RAG** | Falta información, sobre todo si cambia seguido. Actualizar es indexar, no reentrenar: el ciclo más rápido |
| **Fine-tuning completo** | Cambio de comportamiento profundo (estilo, formato, dominio muy especializado) con dataset grande y presupuesto. La más cara y lenta de iterar |
| **PEFT** | El mismo problema, con menos datos y presupuesto, o con varias versiones del mismo modelo base (cada adapter es chico) |
| **Soft-prompting** | Concepto a reconocer; casos muy acotados con pesos abiertos |

**El error más común:** usar fine-tuning o PEFT para "enseñarle hechos nuevos". El modelo los memoriza mal y los mezcla con lo que ya sabía. Para hechos nuevos o cambiantes, RAG es la primera opción.

### Caso para decidir

Una aseguradora quiere resúmenes de siniestros: tiene 3.000 resúmenes aprobados con formato fijo y redacción cuidada, cada resumen cita condiciones de póliza que cambian cada trimestre, el presupuesto es limitado y usan la API gestionada de Gemini.

**Respuesta del curso:**

- **RAG** para las condiciones de póliza, porque cambian: actualizarlas es reindexar.
- **PEFT** para el formato y el estilo: es comportamiento, y 3.000 ejemplos alcanzan de sobra.
- **Fine-tuning completo descartado** por costo: PEFT logra el mismo tipo de resultado.
- **Soft-prompting descartado:** la API gestionada no lo expone.

Lo que se evalúa es justificar cada técnica por el tipo de problema, no adivinar la combinación.

---

## 3. Lección 2: el laboratorio con un dataset preparado

Casi todo ocurre en local, sin costo. Los bloques son acumulativos y van en un solo archivo, `laboratorio_dataset.py`.

### La tarea: clasificar errores del cliente

El cliente HTTP de la Unidad 2.1 lanza distintas excepciones. Un sistema automatizado necesita que el modelo devuelva siempre el mismo formato: JSON con una **categoría fija** y una **acción sugerida**. El modelo ya sabe qué es un `TimeoutError`; lo que falta es consistencia en la salida. **Es un caso de PEFT, no de RAG.**

### El formato de un ejemplo

Cada ejemplo es un par: la entrada y la salida exacta que el modelo debe aprender a producir.

```python
import json
from google.genai import types

ejemplos_raw = [
    ("TimeoutError: la conexion tardo mas de 10 segundos en responder.",
     {"categoria": "red", "accion_sugerida": "reintentar con backoff exponencial"}),
    ("ValueError: la clave de API no tiene el formato esperado.",
     {"categoria": "autenticacion", "accion_sugerida": "revisar GEMINI_API_KEY, no reintentar"}),
    ("429 RESOURCE_EXHAUSTED: se supero el limite de peticiones por minuto.",
     {"categoria": "cuota", "accion_sugerida": "esperar y reintentar, con backoff"}),
    ("API key not valid. Please pass a valid API key.",
     {"categoria": "autenticacion", "accion_sugerida": "revisar GEMINI_API_KEY, no reintentar"}),
    ("RuntimeError: Your system has an unsupported version of sqlite3.",
     {"categoria": "entorno", "accion_sugerida": "instalar pysqlite3-binary"}),
    ("ModuleNotFoundError: No module named langchain_chroma.",
     {"categoria": "entorno", "accion_sugerida": "instalar dependencia faltante"}),
    ("PermissionError al crear la carpeta del vector store.",
     {"categoria": "entorno", "accion_sugerida": "revisar permisos de escritura"}),
    ("InvalidArgumentError: Collection expecting embedding with dimension of 768, got 1536.",
     {"categoria": "consistencia_indice", "accion_sugerida": "reindexar con el mismo modelo de embeddings"}),
]

examples = [
    types.TuningExample(text_input=texto, output=json.dumps(salida, ensure_ascii=False))
    for texto, salida in ejemplos_raw
]

print(len(examples), "ejemplos construidos")
print(examples[0])
```

```text
8 ejemplos construidos
output='{"categoria": "red", "accion_sugerida": "reintentar con backoff exponencial"}' text_input='TimeoutError: la conexion tardo mas de 10 segundos en responder.'
```

**`output` es un string con JSON**, no un diccionario: se arma con `json.dumps(..., ensure_ascii=False)`. Los ejemplos salen de los errores reales de las guías de los Bloques 24 y 25.

### Validar antes de entrenar

Un output que no es JSON, un duplicado o un campo vacío no se descubren mirando el código: se descubren horas después, cuando el modelo entrenado responde mal. La validación local es gratis:

```python
def validar_dataset(examples, claves_esperadas=("categoria", "accion_sugerida")):
    problemas = []
    vistos = set()
    for i, ej in enumerate(examples):
        if not ej.text_input or not ej.text_input.strip():
            problemas.append(f"ejemplo {i}: text_input vacio")
        if not ej.output or not ej.output.strip():
            problemas.append(f"ejemplo {i}: output vacio")
            continue
        if ej.text_input in vistos:
            problemas.append(f"ejemplo {i}: text_input duplicado")
        vistos.add(ej.text_input)
        try:
            salida = json.loads(ej.output)
        except json.JSONDecodeError:
            problemas.append(f"ejemplo {i}: output no es JSON valido")
            continue
        for clave in claves_esperadas:
            if clave not in salida:
                problemas.append(f'ejemplo {i}: output no tiene la clave "{clave}"')
    return problemas


problemas = validar_dataset(examples)
print(f"{len(examples)} ejemplos, {len(problemas)} problemas encontrados")
for p in problemas:
    print(" -", p)
```

```text
8 ejemplos, 0 problemas encontrados
```

### Cero problemas de formato no es un buen dataset

El validador mira cada ejemplo por separado, no el conjunto. Un dataset desbalanceado entrena un modelo sesgado hacia la categoría más frecuente:

```python
from collections import Counter


def chequear_balance(ejemplos_raw):
    categorias = Counter(salida["categoria"] for _, salida in ejemplos_raw)
    return categorias


balance = chequear_balance(ejemplos_raw)
for categoria, cuenta in balance.most_common():
    print(f"{categoria}: {cuenta}")

maximo = max(balance.values())
minimo = min(balance.values())
print(f"categoria mas representada: {maximo} ejemplos")
print(f"categoria menos representada: {minimo} ejemplos")
print(f"razon max/min: {maximo / minimo:.1f}x")
```

```text
entorno: 3
autenticacion: 2
red: 1
cuota: 1
consistencia_indice: 1

categoria mas representada: 3 ejemplos
categoria menos representada: 1 ejemplos
razon max/min: 3.0x
```

Con 8 ejemplos, una razón de 3x es visible pero no grave. Con 200 de "entorno" y 3 de "cuota", el modelo clasificaría casi todo como "entorno" por pura frecuencia.

### El tuning es asíncrono

`client.tunings.tune(...)` no espera a que termine: devuelve un trabajo en curso. El SDK expone 12 estados (`JobState`): `QUEUED`, `PENDING`, `RUNNING`, `SUCCEEDED`, `FAILED`, `CANCELLING`, `CANCELLED`, `PAUSED`, `EXPIRED`, `UPDATING`, `PARTIALLY_SUCCEEDED` y `UNSPECIFIED`.

El estado se consulta con **`client.tunings.get`**. Volver a llamar a `tune` crearía un trabajo nuevo:

```python
import time


def esperar_a_que_termine(client, nombre_trabajo, intervalo_segundos=30):
    """Consulta el estado del trabajo hasta que termine, en cualquier sentido."""
    estados_finales = {
        types.JobState.JOB_STATE_SUCCEEDED,
        types.JobState.JOB_STATE_FAILED,
        types.JobState.JOB_STATE_CANCELLED,
        types.JobState.JOB_STATE_PARTIALLY_SUCCEEDED,
    }
    while True:
        trabajo = client.tunings.get(name=nombre_trabajo)
        print(f"estado actual: {trabajo.state}")
        if trabajo.state in estados_finales:
            return trabajo
        time.sleep(intervalo_segundos)
```

Un trabajo real tarda minutos u horas. La pausa de 30 segundos evita saturar la API; es un punto de partida, no un número mágico.

### Comprobar que el validador detecta errores

No basta con que corra sin error: tiene que encontrar los problemas.

```python
examples_rotos = examples + [
    types.TuningExample(text_input="", output='{"categoria": "red"}'),
    types.TuningExample(text_input=ejemplos_raw[0][0], output="no es json"),
]
problemas2 = validar_dataset(examples_rotos)
print(f"{len(examples_rotos)} ejemplos, {len(problemas2)} problemas encontrados")
for p in problemas2:
    print(" -", p)
```

```text
10 ejemplos, 4 problemas encontrados
 - ejemplo 8: text_input vacio
 - ejemplo 8: output no tiene la clave "accion_sugerida"
 - ejemplo 9: text_input duplicado
 - ejemplo 9: output no es JSON valido
```

El validador no se detiene en el primer problema: reporta todos. Comprobado en local con la indentación corregida.

### El trabajo de tuning (demostrativo)

No se ejecuta en la lección: requiere tuning habilitado en la cuenta y puede generar costo.

```python
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

dataset = types.TuningDataset(examples=examples)

config = types.CreateTuningJobConfig(
    tuning_mode=types.TuningMode.TUNING_MODE_PEFT_ADAPTER,
    adapter_size=types.AdapterSize.ADAPTER_SIZE_FOUR,
    epoch_count=5,
    tuned_model_display_name="clasificador-errores-cliente",
)

try:
    trabajo = client.tunings.tune(
        base_model="models/gemini-2.0-flash",
        training_dataset=dataset,
        config=config,
    )
    print(trabajo)
except Exception as error:
    print("No se pudo crear el trabajo de tuning:", error)
```

`ADAPTER_SIZE_FOUR` es razonable para un dataset chico. Un `THIRTY_TWO` sobre 8 ejemplos probablemente memorice en vez de generalizar.

### Si algo no sale como esperabas

- **"output no es JSON valido" en un ejemplo que se ve bien:** comillas simples. Python acepta `{'categoria': 'red'}` como diccionario, pero `json.loads` exige comillas dobles. Por eso se usa `json.dumps`.
- **¿Alcanzan menos de 10 ejemplos?** El curso no fija una cifra: hay que consultar la documentación oficial. Más ejemplos y más variados generalizan mejor.
- **`ModuleNotFoundError` en `google.genai`:** el SDK no está en el entorno activo.

---

## 4. Lección 3: la actividad

Preparar y validar **tu propio** dataset de tuning, sobre un problema de comportamiento consistente de tu proyecto. Si tu candidato es "el modelo no sabe X", es un caso de RAG, no de esta actividad.

La API key solo hace falta si llegas a enviar el trabajo; preparar y validar no la usan.

### Paso 1: elegir la tarea y escribir al menos 10 ejemplos

| Tipo de tarea | Ejemplo |
|---|---|
| **Clasificación con formato fijo** | Como la lección 2, con tus categorías |
| **Reformateo consistente** | Texto libre a una estructura fija (extraer campos a JSON) |
| **Tono o estilo consistente** | Respuestas con el mismo registro o estructura, sin importar la pregunta |

El curso muestra un ejemplo resuelto con 7 tickets de soporte (`intencion` y `prioridad`). Es un modelo de estructura, no de contenido:

```python
import json
from google.genai import types

ejemplos_raw = [
    ("No puedo iniciar sesion desde ayer: dice que mi contrasena es incorrecta aunque ya la cambie dos veces.",
     {"intencion": "acceso", "prioridad": "alta"}),
    ("Me cobraron dos veces la suscripcion de este mes, necesito el reembolso de uno de los cargos.",
     {"intencion": "facturacion", "prioridad": "alta"}),
    ("Quisiera saber si el plan Pro incluye mas de un usuario, no es urgente.",
     {"intencion": "consulta_plan", "prioridad": "baja"}),
    ("La aplicacion se cierra sola cada vez que intento subir una foto.",
     {"intencion": "falla_tecnica", "prioridad": "media"}),
    ("Quiero dar de baja mi cuenta al terminar el mes, gracias.",
     {"intencion": "cancelacion", "prioridad": "media"}),
    ("No me llega el correo para restablecer la contrasena.",
     {"intencion": "acceso", "prioridad": "media"}),
    ("Hay un cargo en mi tarjeta que no reconozco y quiero que lo revisen hoy.",
     {"intencion": "facturacion", "prioridad": "alta"}),
]

examples = [
    types.TuningExample(text_input=texto, output=json.dumps(salida, ensure_ascii=False))
    for texto, salida in ejemplos_raw
]
```

### Paso 2: revisar el balance

La versión de la actividad recibe la clave que clasifica y usa anotaciones de tipos:

```python
from collections import Counter


def chequear_balance(ejemplos_raw: list[tuple[str, dict]], clave: str) -> Counter:
    categorias = Counter(salida[clave] for _, salida in ejemplos_raw)
    return categorias


balance = chequear_balance(ejemplos_raw, "intencion")
for categoria, cuenta in balance.most_common():
    print(f"{categoria}: {cuenta}")
```

```text
acceso: 2
facturacion: 2
consulta_plan: 1
falla_tecnica: 1
cancelacion: 1
```

Las anotaciones (`-> Counter`, `clave: str`) no cambian lo que hace el código, pero documentan qué recibe y devuelve cada función.

### Paso 3: validar

Es el mismo `validar_dataset` de la lección 2, con anotaciones de tipos y `claves_esperadas` obligatorio:

```python
def validar_dataset(
    examples: list[types.TuningExample], claves_esperadas: tuple[str, ...]
) -> list[str]:
    ...  # mismo cuerpo que en la lección 2


problemas = validar_dataset(examples, claves_esperadas=("intencion", "prioridad"))
print(f"{len(examples)} ejemplos, {len(problemas)} problemas encontrados")
```

```text
7 ejemplos, 0 problemas encontrados
```

**Lo que debe cumplirse siempre:**

- **`validar_dataset` devuelve una lista vacía** antes de enviar nada.
- **Al menos 10 ejemplos**, cubriendo más de una categoría. Diez ejemplos idénticos en estructura solo enseñan a memorizar.
- **Cada output es exactamente lo que quieres que el modelo produzca:** va a imitar tus ejemplos tal cual, errores de formato incluidos.

### Paso 4 (opcional): seguir el estado del trabajo

Si envías el trabajo, se reutiliza `esperar_a_que_termine` con anotaciones (`client: genai.Client`, `-> types.TuningJob`). Para interrumpirlo, **`client.tunings.cancel(name=nombre_trabajo)`**: matar el script que consulta no cancela el trabajo ni libera los recursos.

### Si algo no sale como esperabas

- **¿RAG o PEFT?** ¿Al modelo le falta información, o su comportamiento no es consistente? Si dudas, probablemente necesitas las dos.
- **Error de autenticación o cuota en `tune(...)`:** son los mismos de siempre; revisa la clave antes de sospechar del dataset.
- **`esperar_a_que_termine` tarda mucho:** es normal, minutos u horas.

### Cómo se prueba

1. **Balance:** `chequear_balance` sobre tu dataset, sin categorías que dominen de forma extrema. Si dudas, agrega ejemplos a las menos representadas.
2. **Validación:** `validar_dataset` devuelve una lista vacía.
3. **Detección de errores:** rompe un ejemplo a propósito (una clave faltante, un `text_input` duplicado) y confirma que el validador lo detecta.
4. **(Opcional) Envío:** si tu cuenta tiene tuning habilitado, `client.tunings.tune(...)` y guarda el nombre del trabajo.

### Entrega

```bash
git add dataset_tuning.py
git commit -m "agrega dataset validado para personalización con PEFT"
git push
```

### Errores frecuentes

| Error | Por qué importa |
|---|---|
| Elegir una tarea de conocimiento ("que el modelo sepa X") | Eso es RAG, no tuning |
| 10 ejemplos que son variaciones mínimas del mismo caso | No generaliza, solo repite un patrón |
| Saltarse la validación porque "se ve bien" | Las comillas simples son invisibles a simple vista y la validación las atrapa gratis |

---

## 5. Inconsistencias del material

Revisadas en local con `google-genai` 2.30.1.

1. **Otra vez tabulaciones mezcladas con espacios.** En `validar_dataset` (lecciones 2 y 3), la línea `problemas.append(f'ejemplo {i}: output no tiene la clave ...')` usa espacios dentro de un bloque con tabulaciones, y da `TabError`. En esta guía está reindentado. Con la indentación corregida, el validador da exactamente los 4 problemas del curso.
2. **`esperar_a_que_termine` puede quedar en un bucle infinito.** Los estados finales no incluyen `JOB_STATE_EXPIRED`. Si el trabajo expira, el bucle nunca termina. Conviene agregarlo al conjunto.
3. **`base_model="models/gemini-2.0-flash"` está escrito a mano.** Qué modelos admiten tuning, y por qué vía (API de Gemini o plataforma empresarial), hay que verificarlo en la documentación vigente antes de enviar un trabajo. No se probó porque no es parte de la entrega.
4. **La actividad pide al menos 10 ejemplos y su ejemplo resuelto tiene 7.** El curso lo aclara, pero el "resultado esperado" de 7 no cumple el propio requisito.
5. **El curso dice que el SDK "corre por debajo de `langchain-google-genai`"**, pero igual pide instalar `google-genai` aparte. En este repo ya estaba instalado.
6. **`batch_size` aparece en la lista de campos** que deciden el costo, pero el propio SDK dice que no aplica a modelos Gemini. Configurarlo no tiene efecto.
7. **El mensaje de commit no sigue el prefijo convencional** (`feat:`) que usa el repositorio.

---

## 6. Cómo aplicarlo a este repositorio

### Lo que ya tienes

- `google-genai` 2.30.1 instalado en `venv` y `GEMINI_API_KEY` en `.env`: `verificar_entorno.py` debería pasar.
- La parte de **información** del asistente ya está resuelta con **RAG** (Unidad 2.5, colección `asistente_social`). Esta actividad no debe repetirla.

### Una tarea de comportamiento consistente

El asistente necesita **clasificar cada mensaje del usuario en un trámite fijo** antes de responder. El modelo ya entiende los mensajes; lo que falta es que devuelva siempre el mismo JSON. Es el caso de "clasificación con formato fijo", y no requiere información nueva.

Propuesta de formato: `{"tramite": ..., "accion": ...}`.

| `tramite` | Mensaje típico |
|---|---|
| `fonasa` | Actualizar el tramo de Fonasa |
| `registro_social` | Actualizar los datos del Registro Social de Hogares |
| `ingreso` | Calcular el ingreso por integrante |
| `nota` | Guardar o corregir una nota del grupo familiar |
| `solicitud` | Pedir una actualización del Registro Social |
| `fuera_de_alcance` | Montos de bonos, normativa, otros trámites |

`accion` puede ser una acción corta y fija por trámite, por ejemplo "orientar canales" o "pedir ingreso y cantidad de integrantes".

**Cuidados al escribir los ejemplos:**

- **Al menos 2 por trámite** (12 o más en total), para que `chequear_balance` no muestre una categoría dominante.
- **Sin RUT ni datos personales** en los `text_input`, igual que en el resto del proyecto. Se pueden incluir mensajes que intentan dar un RUT, con salida `fuera_de_alcance` o `nota` según la regla del asistente.
- **Sin montos ni tramos inventados** en los `output`: la salida es una categoría y una acción, nunca un dato.

### Entrega

```bash
git add src/dataset_tuning.py
git commit -m "feat: agrega dataset validado para personalización con PEFT"
```

Preparar y validar el dataset no llama a la API. El paso 4 (enviar el trabajo) es opcional y puede generar costo: no lo ejecutes sin revisar antes si tu cuenta tiene tuning habilitado.
