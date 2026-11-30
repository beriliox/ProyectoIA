# Bloque 12: cliente modular de consumo de APIs, con reintentos

Clase del 25 de noviembre de 2026. Esta guía explica el Bloque 12 del curso (primer bloque del Módulo 2, Unidad 2.1), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Un cliente que aguanta: autenticación y rate limits | [15611](https://learning-pro.skillnest.com/mod/page/view.php?id=15611) |
| 2 | Reintento ante error del proveedor, construido en vivo | [15612](https://learning-pro.skillnest.com/mod/page/view.php?id=15612) |
| 3 | Desarrolla tu cliente modular de consumo de modelos [Actividad práctica] | [15613](https://learning-pro.skillnest.com/mod/page/view.php?id=15613) |

**Este bloque tiene entrega:** `cliente.py`, con su commit.

---

## 1. El panorama general

En el Gate 1 tu miniaplicación aprendió a armar una petición, enviarla, leer la respuesta y manejar un error puntual. El Módulo 2 le pide otra cosa: **que aguante un uso real**, con muchas peticiones seguidas.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Clasificar los errores según si se resuelven esperando o no | 401/403 → `ValueError`; 429, 5xx y fallas de red → `TimeoutError`; `timeout=10`; `Retry-After` |
| 2 | Una función que reintenta sola | `con_reintento(funcion, intentos, espera_segundos)` con `lambda` |
| 3 | Actividad: todo detrás de una sola función | `consultar_modelo(pregunta)` que convierte "reintentos agotados" en `RuntimeError` |

---

## 2. Lección 1: autenticación y rate limits

### Las constantes que asume la lección

Todos los bloques usan `URL` y `headers` definidos a nivel de módulo:

```python
import os
import requests

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"gemini-3.8-flash:generateContent?key={GEMINI_API_KEY}"
)
headers = {"Content-Type": "application/json"}
```

Si copias una función suelta sin este bloque, falla con `NameError`, no con el error que la lección quiere mostrar.

### Dos fallas con soluciones opuestas

| Falla | Código HTTP | ¿Es momentánea? | Qué hacer |
|---|---|---|---|
| Credencial inválida, vencida o sin permiso | 401 o 403 | No, es de configuración | Fallar rápido con un mensaje claro; reintentar no arregla nada |
| Límite de uso (rate limit) | 429 | Sí | Esperar y reintentar |

Tratarlas igual es el error que este bloque quiere evitar: reintentar un 401 gasta tiempo y peticiones; no reintentar un 429 hace fallar a la aplicación por algo que se resolvía esperando.

### Clasificar con dos excepciones nativas

```python
def enviar_peticion(cuerpo):
    respuesta = requests.post(URL, json=cuerpo, headers=headers)
    if respuesta.status_code in (401, 403):
        raise ValueError("Credencial inválida o sin permiso. Revisa tu GEMINI_API_KEY.")
    if respuesta.status_code == 429:
        raise TimeoutError("Límite de peticiones excedido. Hay que esperar y reintentar.")
    respuesta.raise_for_status()
    return respuesta.json()
```

- **`ValueError`** = "no se arregla reintentando". **`TimeoutError`** = "sí se arregla esperando".
- Quien llame a esta función decide si reintenta mirando **el tipo de excepción**, sin volver a examinar el código HTTP.
- Usar excepciones nativas en vez de propias (`AuthenticationError`) es una simplificación deliberada de esta etapa.

Con una clave inválida a propósito, la consola muestra:

```text
Traceback (most recent call last):
  ...
ValueError: Credencial inválida o sin permiso. Revisa tu GEMINI_API_KEY.
```

Ese traceback **es** la señal que la función está diseñada para producir.

### Los errores temporales del proveedor

Además del 429, hay fallas que también se resuelven esperando: el servidor del proveedor cae (500, 502, 503) o la petición ni siquiera llega (timeout, error de conexión). Se agrupan bajo el mismo `TimeoutError`:

```python
def enviar_peticion(cuerpo):
    try:
        respuesta = requests.post(
            URL, json=cuerpo, headers=headers, timeout=10
        )
    except (
        requests.exceptions.Timeout,
        requests.exceptions.ConnectionError,
    ):
        raise TimeoutError("No se pudo contactar al proveedor. Puede ser momentáneo.")
    if respuesta.status_code in (401, 403):
        raise ValueError("Credencial inválida o sin permiso. Revisa tu GEMINI_API_KEY.")
    if respuesta.status_code == 429 or respuesta.status_code >= 500:
        raise TimeoutError("El proveedor no pudo procesar la petición. Hay que esperar y reintentar.")
    respuesta.raise_for_status()
    return respuesta.json()
```

**`timeout=10` no es un detalle:** sin él, el programa puede quedarse esperando para siempre una respuesta que no llega, en vez de fallar de forma controlada y dejar actuar al reintento.

### `Retry-After`: cuando el proveedor dice cuánto esperar

```python
if respuesta.status_code == 429:
    segundos = respuesta.headers.get("Retry-After")
    mensaje = f"Límite excedido. Reintentar en {segundos}s." if segundos else "Límite excedido."
    raise TimeoutError(mensaje)
```

Si el encabezado viene, es mejor señal que una espera inventada por ti. No todos los proveedores lo envían, y la lección no lo usa todavía.

### Qué significa "aguantar"

No es no fallar nunca: es **fallar de la forma correcta según el problema**. Ante una credencial inválida, fallar rápido para que lo corrijas tú. Ante un límite de uso, no rendirse en el primer intento.

### Acción práctica (no se entrega)

1. Arma `cliente_api.py` con las constantes y la última versión de `enviar_peticion`.
2. Pon una clave inválida a propósito en `.env`.
3. Llama a `enviar_peticion` y confirma que sale `ValueError`.
4. Restaura la clave real.

El curso ofrece un zip ("Práctica cliente API") con `cliente_api.py`, `requirements.txt`, `.env.example` y `README.md`.

---

## 3. Lección 2: reintento construido en vivo

### Primero, verlo funcionar con un mock

Este script no necesita clave ni internet: reemplaza `enviar_peticion` por una versión falsa que falla dos veces y responde bien a la tercera.

```python
import time
from typing import Callable, Any

# --- Mock de "enviar_peticion": simula que el proveedor falla las primeras veces ---

intentos_previos = 0


def enviar_peticion(cuerpo: dict) -> dict:
    global intentos_previos
    intentos_previos += 1
    if intentos_previos < 3:
        raise TimeoutError("Límite de peticiones excedido. Hay que esperar y reintentar.")
    return {"contenido": "Respuesta simulada exitosa", "intento": intentos_previos}


def con_reintento(
    funcion: Callable[[], Any],
    intentos: int = 3,
    espera_segundos: int = 2,
) -> Any:
    for intento in range(1, intentos + 1):
        try:
            return funcion()
        except TimeoutError:
            if intento == intentos:
                raise
            print(f"Intento {intento} de {intentos} falló por límite de uso. Reintentando...")
            time.sleep(espera_segundos)


cuerpo = {"contents": [{"parts": [{"text": "Hola"}]}]}
respuesta = con_reintento(lambda: enviar_peticion(cuerpo))
print(respuesta)
```

```text
Intento 1 de 3 falló por límite de uso. Reintentando...
Intento 2 de 3 falló por límite de uso. Reintentando...
{'contenido': 'Respuesta simulada exitosa', 'intento': 3}
```

Entre cada línea hay una pausa de 2 segundos (`time.sleep`). Si cambias el `3` de `intentos_previos < 3`, cambia cuántas veces falla el mock.

### Del reintento a mano a una función

La versión mínima es un `try` con un segundo intento:

```python
import time

try:
    respuesta = enviar_peticion(cuerpo)
except TimeoutError:
    time.sleep(2)
    respuesta = enviar_peticion(cuerpo)
```

Si el segundo intento también falla, el programa se cae igual, y repetir el bloque a mano no escala. Por eso se generaliza en `con_reintento`, que recibe **la operación a intentar** y la repite.

Las piezas de `con_reintento`:

- **`funcion: Callable[[], Any]`**: algo que se puede llamar sin argumentos. Los type hints no cambian el comportamiento, solo documentan.
- **Solo captura `TimeoutError`.** Un `ValueError` (credencial) se propaga sin reintentar.
- **`if intento == intentos: raise`**: en el último intento deja salir el error, para no reintentar para siempre ni esconder que algo sigue mal.
- **`lambda: enviar_peticion(cuerpo)`**: una función sin argumentos que, al llamarla, hace la petición con ese cuerpo. Es la forma de pasarle la operación a `con_reintento` sin reescribir `enviar_peticion`.

El resto del módulo (`armar_peticion`, `extraer_texto`) no cambia: solo cambia el punto donde se llama a `enviar_peticion`.

**Nota del curso sobre SDKs:** usar `TimeoutError` para el 429 es propio de este módulo hecho con `requests`. Con un SDK, el límite llega con su propia excepción (el curso menciona `openai.RateLimitError` y `google.api_core.exceptions.ResourceExhausted`); la lógica es la misma, cambia la excepción del `except`.

### Lo que le falta a esta versión

Espera siempre 2 segundos. Reintentar demasiado rápido puede volver a chocar con el mismo límite. El Bloque 13 lo cambia por una espera que crece.

### Problemas frecuentes

| Síntoma | Causa | Qué hacer |
|---|---|---|
| Se detiene y no reintenta | La función real lanza otra excepción, no `TimeoutError` | Revisar qué lanza `enviar_peticion` |
| Reintenta pero nunca tiene éxito | Un 401/403 mal clasificado como `TimeoutError` | Revisar la clasificación de la lección 1 |
| Tarda mucho antes de fallar | Con 3 intentos y 2 s, el peor caso espera 4 s (2 esperas) | Normal; crece si subes los números |
| `NameError: name 'con_reintento' is not defined` | La función no está definida ni importada | Definirla antes de usarla o importarla |

---

## 4. Lección 3: la actividad

### Qué es un cliente modular

Hasta el Gate 1, quien usaba tus funciones tenía que saber en qué orden llamarlas y qué podía fallar en cada una. Un cliente modular las envuelve en **una sola función** que recibe una pregunta y devuelve el texto, con la clasificación y el reintento funcionando por dentro, invisibles para quien la usa.

### Qué se construye

1. **`consultar_modelo(pregunta)`** como único punto de entrada: arma, envía con reintento, extrae y devuelve.
2. La clasificación de errores de la lección 1.
3. El reintento de la lección 2, aplicado **dentro** de `consultar_modelo`.
4. Un error claro cuando se agotan los reintentos.

### Importaciones

```python
from cliente_api import armar_peticion, enviar_peticion, extraer_texto
```

Más `con_reintento`, copiada al archivo o importada (por ejemplo, `from cliente_reintento import con_reintento`).

### Convertir el agotamiento en un error propio

```python
def consultar_modelo(
    pregunta: str,
    system_instruction: str = "",
) -> str:
    cuerpo = armar_peticion(pregunta, system_instruction)
    try:
        respuesta = con_reintento(lambda: enviar_peticion(cuerpo))
    except TimeoutError:
        raise RuntimeError("El servicio no respondió tras varios intentos. Intenta más tarde.")
    return extraer_texto(respuesta)
```

- El `TimeoutError` que sale de `con_reintento` es un detalle interno; quien usa el cliente recibe un **`RuntimeError` con un mensaje pensado para él**.
- El `ValueError` no se toca: ya trae un mensaje claro desde `enviar_peticion`.

### Cómo se ve desde afuera

```python
from cliente import consultar_modelo

try:
    respuesta = consultar_modelo("¿Cuál es la capital de Chile?")
    print(respuesta)
except ValueError as error:
    print(f"Error de configuración: {error}")
except RuntimeError as error:
    print(f"El servicio no respondió tras varios intentos: {error}")
```

Quien llama no sabe que hay un `con_reintento`, ni cuántas veces reintentó, ni qué código HTTP falló.

### Cómo se prueba

| Escenario | Resultado esperado |
|---|---|
| Consulta normal | `Santiago es la capital de Chile.` |
| Clave inválida a propósito | `ValueError: Credencial inválida o sin permiso...` de inmediato, sin reintentos |
| Varias consultas rápidas seguidas | Mensajes de reintento y luego la respuesta, o, si se agotan los 3 intentos, `RuntimeError: El servicio no respondió tras varios intentos...` |

### Entrega (como la pide el curso)

```bash
git add cliente.py
git commit -m "agrega cliente modular con reintento y clasificación de errores"
git push
```

### Errores frecuentes

- **Dejar el reintento visible:** si quien llama tiene que envolver `consultar_modelo` en su propio `con_reintento`, el cliente no encapsula nada.
- **Reintentar también la autenticación:** pasa si el `except` es demasiado genérico (`Exception`).
- **No probar los reintentos agotados:** sin provocar una falla real no hay evidencia de ese camino.
- **`NameError: name 'system_instruction'`:** falta el parámetro con valor por defecto.
- **`ModuleNotFoundError: No module named 'cliente_api'`:** los dos archivos no están en la misma carpeta o el nombre no coincide.
