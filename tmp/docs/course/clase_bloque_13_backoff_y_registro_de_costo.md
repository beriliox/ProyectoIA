# Bloque 13: rate limits, backoff y registro de costo por operación

Clase del 25 de noviembre de 2026. Esta guía explica el Bloque 13 del curso (Módulo 2, Unidad 2.1), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Backoff y control de costo, operación por operación | [15614](https://learning-pro.skillnest.com/mod/page/view.php?id=15614) |
| 2 | Provocamos un rate limit a propósito, para aprender a manejarlo | [15615](https://learning-pro.skillnest.com/mod/page/view.php?id=15615) |
| 3 | Límites de uso y registro de costo, ya incorporados al cliente | [15616](https://learning-pro.skillnest.com/mod/page/view.php?id=15616) |

**Este bloque no pide commit propio:** amplía el mismo `cliente.py` del Bloque 12 y pide **dejar escrito un registro del ensayo de rate limit**.

---

## 1. El panorama general

El Bloque 12 dejó dos deudas: la espera fija de 2 segundos entre reintentos y que el cliente no sabe cuánto cuesta cada operación. Están relacionadas: cuanto mejor manejes el límite de uso, menos operaciones desperdiciadas pagas.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Una espera que crece y un costo por operación | Backoff exponencial, `espera_maxima`, jitter con `random.uniform`, `registrar_costo` con `usageMetadata` y `global` |
| 2 | Comprobar el backoff contra un límite real | Un bucle sin esperas que provoca el 429, y el registro escrito del ensayo |
| 3 | El cliente completo, separado por responsabilidad | Las cuatro funciones y el checklist de cierre |

---

## 2. Lección 1: backoff y control de costo

Necesitas `import time` y `import random` al inicio del archivo.

### De espera fija a backoff exponencial

```python
import time


def con_reintento(funcion, intentos=3, espera_base=2):
    for intento in range(1, intentos + 1):
        try:
            return funcion()
        except TimeoutError:
            if intento == intentos:
                raise
            espera = espera_base * (2 ** (intento - 1))
            print(f"Intento {intento} de {intentos} falló. Reintentando en {espera}s...")
            time.sleep(espera)
```

- **`espera_base * (2 ** (intento - 1))`**: la espera se duplica en cada intento: 2, 4, 8... en vez de 2, 2, 2.
- **El parámetro cambia de nombre**, de `espera_segundos` a `espera_base`, porque ya no es una espera fija sino el punto de partida de una progresión.
- La idea: si el proveedor te frenó, 2 segundos después probablemente sigues dentro de la misma ventana; esperar más le da tiempo a liberar tu cuota.

### Un techo y algo de azar

```python
import time
import random

from typing import Callable, Any


def con_reintento(
    funcion: Callable[[], Any],
    intentos: int = 3,
    espera_base: float = 2,
    espera_maxima: float = 30,
) -> Any:
    for intento in range(1, intentos + 1):
        try:
            return funcion()
        except TimeoutError:
            if intento == intentos:
                raise
            espera = min(espera_base * (2 ** (intento - 1)), espera_maxima)
            espera_con_jitter = espera + random.uniform(0, espera * 0.1)
            print(f"Intento {intento} de {intentos} falló. Reintentando en {espera_con_jitter:.1f}s...")
            time.sleep(espera_con_jitter)
```

- **`min(..., espera_maxima)`**: con muchos intentos la espera crece muy rápido (con 6 intentos, la quinta espera sería 32 s); el techo la corta en 30.
- **Jitter (`random.uniform(0, espera * 0.1)`)**: hasta un 10 % extra al azar. Si varias copias del programa reintentan a la vez (por ejemplo, varios compañeros con el mismo ensayo), sin jitter volverían a chocar juntas con el límite.
- 30 s y 10 % son valores razonables para esta miniaplicación, no una regla.
- `con_reintento` sigue capturando `TimeoutError` porque `enviar_peticion` ya tradujo el 429 y los 5xx a esa excepción. Con un SDK, habría que capturar su excepción propia o traducirla antes.

Resultado esperado si dos intentos fallan:

```text
Intento 1 de 3 falló. Reintentando en 2.1s...
Intento 2 de 3 falló. Reintentando en 4.3s...
Santiago es la capital de Chile.
```

### Cuánto cuesta cada llamada

Cada respuesta de la API trae un bloque `usageMetadata` con los tokens de esa operación:

```python
COSTO_POR_1000_TOKENS = 0.002  # referencial, ajusta según el modelo que uses


def registrar_costo(respuesta):
    uso = respuesta.get("usageMetadata", {})
    total_tokens = uso.get("totalTokenCount", 0)
    costo_estimado = (total_tokens / 1000) * COSTO_POR_1000_TOKENS
    print(f"Operación: {total_tokens} tokens, costo estimado: ${costo_estimado:.5f}")
    return costo_estimado
```

- **El precio es referencial**: hay que reemplazarlo por el del modelo real, y revisar si el proveedor cobra distinto la entrada y la salida.
- **`.get(..., {})`** asume que `respuesta` es un diccionario (lo que devuelve `.json()`). Con un SDK de objetos (`respuesta.usage_metadata`) esta línea fallaría con `AttributeError`.

### El acumulado de la sesión

```python
costo_total_sesion = 0


def registrar_costo(respuesta: dict) -> float:
    global costo_total_sesion
    uso = respuesta.get("usageMetadata", {})
    total_tokens = uso.get("totalTokenCount", 0)
    costo_estimado = (total_tokens / 1000) * COSTO_POR_1000_TOKENS
    costo_total_sesion += costo_estimado
    print(f"Operación: {total_tokens} tokens, costo estimado: ${costo_estimado:.5f} (acumulado: ${costo_total_sesion:.5f})")
    return costo_estimado
```

- **`global costo_total_sesion`** es necesario porque la función **modifica** una variable de fuera, no solo la lee.
- **Es un total de la sesión**, no un registro permanente: se reinicia en cada ejecución del script. En Jupyter, en cambio, sigue creciendo entre celdas hasta reiniciar el kernel.
- El curso sugiere que, si el proyecto crece, el acumulado viva dentro de una clase (`self.costo_total`). Para esta miniaplicación alcanza con la variable global.

### Dónde se conecta

`registrar_costo` va **después** de que la respuesta llegó bien:

```python
def consultar_modelo(pregunta: str, system_instruction: str = "") -> str:
    cuerpo = armar_peticion(pregunta, system_instruction)
    try:
        respuesta = con_reintento(lambda: enviar_peticion(cuerpo))
    except TimeoutError:
        raise RuntimeError("El servicio no respondió tras varios intentos. Intenta más tarde.")
    registrar_costo(respuesta)
    return extraer_texto(respuesta)
```

Si se llamara antes, contaría operaciones que fallaron.

### Problemas frecuentes

| Síntoma | Causa | Qué hacer |
|---|---|---|
| `usageMetadata` vacío | La respuesta era un error | Llamar a `registrar_costo` solo tras una respuesta exitosa |
| `AttributeError` al leer los tokens | Cambiaste a un SDK de objetos | Leer con punto (`respuesta.usage_metadata...`) |
| `NameError: name 'time'` o `'random'` | Faltan las importaciones | Agregarlas al inicio |
| El acumulado no crece como esperas | Cada `python archivo.py` es un proceso nuevo | Es lo esperado |

---

## 3. Lección 2: provocar un rate limit a propósito

### Por qué provocarlo

Un error que solo existe en la teoría es fácil de manejar mal sin notarlo: una espera mal calculada, un mensaje que no llega, un costo registrado dos veces. Provocarlo en un entorno controlado los saca a la luz.

### El ensayo

Con `consultar_modelo`, `registrar_costo` y `costo_total_sesion` ya en `cliente.py`, se agrega al final, dentro de `if __name__ == "__main__":`, un bucle sin esperas:

```python
if __name__ == "__main__":
    for i in range(10):
        try:
            respuesta = consultar_modelo(f"Pregunta de prueba número {i}")
            print(f"Respuesta {i}: {respuesta[:40]}...")
        except RuntimeError as error:
            print(f"Respuesta {i} falló definitivamente: {error}")

    print(f"Costo total del ensayo: ${costo_total_sesion:.5f}")
```

- **Se captura `RuntimeError`**, no el 429: `consultar_modelo` ya lo convirtió. El bucle solo reacciona si la operación falló definitivamente.
- **Si 10 peticiones no alcanzan** para topar el límite, sube el número. El objetivo es forzar el error, no adivinar el número exacto.
- **El ensayo cuesta tokens reales**: preguntas cortas, y la última línea muestra cuánto se gastó.

### Qué observar

- Esperas que **crecen** (cerca de 2, 4 y 8 s), no siempre la misma.
- **Costo registrado solo en las peticiones exitosas**: una que agota los reintentos no debe tener línea de costo.
- En el peor caso, un `RuntimeError` claro, nunca una excepción cruda de `requests`.

### Errores frecuentes

- **Registrar el costo antes de confirmar la respuesta**: se cuentan operaciones fallidas.
- **Confundir un error propio con el rate limit**: si falla de inmediato en la primera petición, probablemente es un `ValueError` de credencial.
- **Repetir el ensayo sin esperar**: si la cuota no se liberó, sigues topando el límite aunque el backoff funcione.

### El registro del ensayo

El curso pide anotar lo observado, con este formato:

```markdown
## Registro del ensayo de rate limit

- Fecha: 2026-09-09
- Peticiones enviadas: 10
- Petición donde apareció el primer 429: la número 6
- Esperas observadas: 2.1s, 4.3s, 8.2s (backoff exponencial con jitter, correcto)
- Costo total del ensayo: $0.00042
- Resultado: todas las peticiones terminaron con éxito tras reintentar
```

Los valores de ese ejemplo son del curso, no tuyos.

---

## 4. Lección 3: el cliente completo

Cada función tiene **una sola responsabilidad**:

| Función | Responsabilidad | Lo que no sabe |
|---|---|---|
| `enviar_peticion` | Única que habla con el proveedor y traduce 401/403/429/5xx a excepciones | Nada de reintentos ni costos |
| `con_reintento` | Única que decide cuándo reintentar y cuánto esperar | Nada de la API, solo de `TimeoutError` |
| `registrar_costo` | Única que sabe de tokens y precios; mide y acumula | No toma decisiones |
| `consultar_modelo` | Única que conoce el resto de la aplicación; orquesta a las otras tres | — |

### Script completo

```python
import os
import time
import random
import requests
from dotenv import load_dotenv
from typing import Callable, Any

from cliente_api import armar_peticion, extraer_texto  # del Gate 1

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"gemini-3.8-flash:generateContent?key={GEMINI_API_KEY}"
)
headers = {"Content-Type": "application/json"}


def enviar_peticion(cuerpo: dict) -> dict:
    try:
        respuesta = requests.post(URL, json=cuerpo, headers=headers, timeout=10)
    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
        raise TimeoutError("No se pudo contactar al proveedor. Puede ser momentáneo.")
    if respuesta.status_code in (401, 403):
        raise ValueError("Credencial inválida o sin permiso. Revisa tu GEMINI_API_KEY.")
    if respuesta.status_code == 429 or respuesta.status_code >= 500:
        raise TimeoutError("El proveedor no pudo procesar la petición. Hay que esperar y reintentar.")
    respuesta.raise_for_status()
    return respuesta.json()


def con_reintento(
    funcion: Callable[[], Any],
    intentos: int = 3,
    espera_base: float = 2,
    espera_maxima: float = 30,
) -> Any:
    for intento in range(1, intentos + 1):
        try:
            return funcion()
        except TimeoutError:
            if intento == intentos:
                raise
            espera = min(espera_base * (2 ** (intento - 1)), espera_maxima)
            time.sleep(espera + random.uniform(0, espera * 0.1))


COSTO_POR_1000_TOKENS = 0.002  # referencial, ajusta según el modelo que uses
costo_total_sesion = 0.0


def registrar_costo(respuesta: dict) -> float:
    global costo_total_sesion
    uso = respuesta.get("usageMetadata", {})
    total_tokens = uso.get("totalTokenCount", 0)
    costo_estimado = (total_tokens / 1000) * COSTO_POR_1000_TOKENS
    costo_total_sesion += costo_estimado
    return costo_estimado


def consultar_modelo(pregunta: str, system_instruction: str = "") -> str:
    cuerpo = armar_peticion(pregunta, system_instruction)
    try:
        respuesta = con_reintento(lambda: enviar_peticion(cuerpo))
    except TimeoutError:
        raise RuntimeError("El servicio no respondió tras varios intentos. Intenta más tarde.")
    registrar_costo(respuesta)
    return extraer_texto(respuesta)


if __name__ == "__main__":
    respuesta = consultar_modelo("¿Cuál es la capital de Chile?")
    print(respuesta)
    print(f"Costo acumulado de la sesión: ${costo_total_sesion:.5f}")
```

```text
Santiago es la capital de Chile.
Costo acumulado de la sesión: $0.00008
```

En esta versión final, `con_reintento` y `registrar_costo` **ya no imprimen** nada; por eso la salida es más corta que en las lecciones anteriores.

### Qué cambió desde el Bloque 12

| Antes | Ahora |
|---|---|
| Espera fija de 2 s | Backoff exponencial con techo y jitter |
| Sin registro de costo | `registrar_costo` por operación exitosa y acumulado de sesión |
| Errores revisados leyendo código | Comprobados provocando un rate limit real, con registro del ensayo |

### Checklist de cierre

- `con_reintento` usa backoff exponencial **con techo y jitter**.
- El costo se registra con los **tokens reales** de cada respuesta exitosa y se acumula en `costo_total_sesion`.
- **Provocaste un rate limit real** y lo dejaste documentado.
- Con reintentos agotados, el resultado final sigue siendo un `RuntimeError` claro.

### Lo que todavía falta

Todo se verificó a mano. Eso no se repite solo ni avisa si un cambio futuro rompe algo: es lo que cierra el Bloque 14 con pruebas unitarias.

### Problemas frecuentes

- `NameError: name 'COSTO_POR_1000_TOKENS'`: la constante debe estar a nivel de módulo, antes de `registrar_costo`.
- `KeyError` en `usageMetadata`: usar `.get("usageMetadata", {})`, no corchetes.
- `NameError: name 'URL'` o `'headers'`: constantes no definidas antes de `enviar_peticion`.
- `NameError: name 'system_instruction'`: falta el parámetro con valor por defecto.
