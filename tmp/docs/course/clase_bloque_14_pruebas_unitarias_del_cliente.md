# Bloque 14: pruebas unitarias sobre el cliente modular

Clase del 25 de noviembre de 2026. Esta guía explica el Bloque 14 del curso (Módulo 2, cierre de la Unidad 2.1), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Pruebas unitarias: la prueba de que tu cliente funciona | [15641](https://learning-pro.skillnest.com/mod/page/view.php?id=15641) |
| 2 | Checklist de cliente modular: qué se revisa | [15642](https://learning-pro.skillnest.com/mod/page/view.php?id=15642) |
| 3 | Escribe tus pruebas unitarias y verifica que pasen [Actividad core] | [15643](https://learning-pro.skillnest.com/mod/page/view.php?id=15643) |

**Este bloque tiene entrega:** `test_cliente.py` y `requirements.txt`, con su commit.

---

## 1. El panorama general

Hasta ahora el cliente se verificó a mano: correr, mirar la consola, leer el mensaje. Eso no se repite solo ni avisa si un cambio de la próxima semana rompe algo. Una prueba unitaria automatiza esa pregunta para poder hacerla cientos de veces.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Las primeras pruebas, sin llamar a la API | `pytest`, `assert`, `unittest.mock.patch` y `Mock`, `pytest.raises` |
| 2 | Qué tiene que cubrir la suite, función por función | La tabla de casos, qué no probar, el orden de prioridad, nombres descriptivos |
| 3 | Actividad: la suite completa en verde | Ejemplos para `con_reintento`, `consultar_modelo` y `registrar_costo`; fixture `autouse` |

---

## 2. Lección 1: la primera prueba unitaria

### Qué es

Una función corta que llama a una pieza de tu código con una entrada conocida y confirma con `assert` que el resultado es el esperado:

```python
def suma(a, b):
    return a + b


def test_suma():
    assert suma(2, 3) == 5
```

`pytest` ejecuta solo las funciones cuyo nombre empieza con `test_`, dentro de archivos que también empiezan con `test_`. No viene con Python: `pip install pytest` y agregarlo a `requirements.txt`.

### Por qué no contra la API real

Cada ejecución gastaría tokens, sería lenta y no podrías controlar la respuesta (no puedes pedirle al proveedor un 401 a propósito). La solución es **mockear**: reemplazar, solo durante la prueba, la parte que habla con el proveedor por una versión falsa que controlas. `unittest.mock` viene en la librería estándar.

### Dónde va cada archivo

```text
mi_proyecto/
├── cliente.py
├── test_cliente.py
├── requirements.txt
└── .env
```

### Las tres primeras pruebas

```python
from unittest.mock import patch, Mock

import pytest

from cliente import enviar_peticion


def test_enviar_peticion_credencial_invalida():
    respuesta_falsa = Mock(status_code=401)

    with patch("cliente.requests.post", return_value=respuesta_falsa):
        with pytest.raises(ValueError):
            enviar_peticion({"pregunta": "test"})


def test_enviar_peticion_limite_de_uso():
    respuesta_falsa = Mock(status_code=429)

    with patch("cliente.requests.post", return_value=respuesta_falsa):
        with pytest.raises(TimeoutError):
            enviar_peticion({"pregunta": "test"})


def test_enviar_peticion_exito():
    respuesta_falsa = Mock(status_code=200)
    respuesta_falsa.json.return_value = {"texto": "respuesta simulada"}

    with patch("cliente.requests.post", return_value=respuesta_falsa):
        resultado = enviar_peticion({"pregunta": "test"})

    assert resultado == {"texto": "respuesta simulada"}
```

Las piezas:

- **`Mock(status_code=401)`**: un objeto falso que tiene el atributo `status_code` con el valor que tú eliges.
- **`patch("cliente.requests.post", return_value=...)`**: mientras dura el `with`, `requests.post` **tal como lo ve `cliente.py`** devuelve el objeto falso. La ruta apunta al módulo donde se usa, no a la librería.
- **`pytest.raises(ValueError)`**: la prueba pasa solo si dentro del bloque se lanza esa excepción.
- **`respuesta_falsa.json.return_value = ...`**: un `Mock` no sabe qué devolver al llamar `.json()`; hay que decírselo, o devuelve otro `Mock`.
- **El camino feliz también se prueba**: si al corregir un error rompes el caso exitoso, las pruebas de error no te lo dicen.

### Cuando una prueba falla

`pytest` muestra qué esperaba y qué recibió. Es una pista, no una invitación a cambiar el `assert` hasta que pase. Para iterar sobre una sola prueba:

```bash
pytest test_cliente.py::test_enviar_peticion_exito -v
```

Resultado esperado de la suite de la lección:

```text
test_cliente.py::test_enviar_peticion_credencial_invalida PASSED
test_cliente.py::test_enviar_peticion_limite_de_uso PASSED
test_cliente.py::test_enviar_peticion_exito PASSED

3 passed in 0.12s
```

### Problemas frecuentes

| Síntoma | Causa | Qué hacer |
|---|---|---|
| `ModuleNotFoundError: No module named 'cliente'` | `pytest` no se corre desde la carpeta de `cliente.py` | Correrlo desde la raíz del proyecto |
| El `patch` no tiene efecto | La ruta apunta a `requests.post` en general | `patch("cliente.requests.post")`, con el nombre real del módulo |
| `AssertionError` en el caso de éxito | No se configuró `json.return_value` | Asignarlo antes del `with patch(...)` |
| `collected 0 items` | El archivo o las funciones no empiezan con `test_` | Renombrarlos |

---

## 3. Lección 2: el checklist de la suite

### Qué debe cubrir

| Función | Qué debe verificar |
|---|---|
| `enviar_peticion` | 401 o 403 → `ValueError`. 429 o 500+ → `TimeoutError`. Éxito → devuelve el JSON tal cual. |
| `con_reintento` | Reintenta ante `TimeoutError`. No reintenta ante otra excepción. Al agotar los intentos, deja salir la excepción original. |
| `registrar_costo` | Calcula el costo correcto a partir de un `totalTokenCount` conocido. Lo suma a `costo_total_sesion`. |
| `consultar_modelo` | Convierte un `TimeoutError` agotado en `RuntimeError`. Deja pasar un `ValueError` sin cambios. |

El curso aclara que no es una prueba por fila: es **al menos una prueba por cada oración** de la columna derecha.

### Qué no hace falta probar

- **La API real**, nunca dentro de la suite automática.
- **El valor exacto de la espera con jitter**, que es aleatoria por diseño. Se comprueba que `time.sleep` **se llamó**, no con cuánto:

```python
from unittest.mock import patch

from cliente import con_reintento


def test_con_reintento_espera_entre_intentos():
    intentos = {"n": 0}

    def funcion_que_falla_una_vez():
        intentos["n"] += 1
        if intentos["n"] == 1:
            raise TimeoutError("simulado")
        return "ok"

    with patch("cliente.time.sleep") as mock_sleep:
        resultado = con_reintento(funcion_que_falla_una_vez)

    assert resultado == "ok"
    mock_sleep.assert_called_once()
```

`intentos = {"n": 0}` es un diccionario para poder modificar el contador desde la función interna sin `nonlocal`. `assert_called_once()` confirma que hubo exactamente una espera.

- **Todos los códigos HTTP**: solo los que el cliente clasifica (401, 403, 429, 500+ y el éxito).

### Por qué el checklist importa más que la cantidad

Diez pruebas del camino feliz valen menos que cuatro que cubren los errores de la tabla. Una prueba útil **falla exactamente cuando algo se rompe** y no falla cuando no se rompió nada.

### Si no alcanza el tiempo, este orden

1. **Clasificación de errores en `enviar_peticion`**: todo lo demás hereda sus errores.
2. **Conversión de errores en `consultar_modelo`**: es lo que ve quien usa el cliente.
3. **`con_reintento`**: si falla, reintenta de más o de menos.
4. **`registrar_costo`**: un error ahí solo cambia el número reportado.

### Nombres que dicen qué falló

```text
test_enviar_peticion_credencial_invalida
test_enviar_peticion_limite_de_uso
test_enviar_peticion_exito
test_con_reintento_agota_intentos
test_con_reintento_no_reintenta_value_error
test_registrar_costo_acumula
test_consultar_modelo_convierte_error
```

Frente a `test_1` o `test_error`, estos nombres dicen qué se rompió sin abrir el archivo.

### Problemas frecuentes al mockear

- **El `patch` no hace nada:** `patch("requests.post")` no alcanza; hace falta `patch("cliente.requests.post")`.
- **`AttributeError` al mockear `time.sleep`:** si el módulo hace `import time`, la ruta es `cliente.time.sleep`.

---

## 4. Lección 3: la actividad

### Qué se construye

1. Al menos una prueba por escenario del checklist, cubriendo las cuatro funciones.
2. Mocks para la API y para el tiempo: la suite corre en segundos y sin gastar tokens.
3. Nombres descriptivos.

`test_cliente.py` va en la misma carpeta que `cliente.py`.

### Los ejemplos que faltaban

**`con_reintento` agota los intentos:**

```python
import pytest

from unittest.mock import patch

from cliente import con_reintento


def test_con_reintento_agota_intentos():
    def siempre_falla():
        raise TimeoutError("simulado")

    with patch("cliente.time.sleep"):
        with pytest.raises(TimeoutError):
            con_reintento(siempre_falla, intentos=3)
```

**`consultar_modelo` convierte el error:** se mockea `con_reintento` entero para que lance el error directamente.

```python
from unittest.mock import patch

import pytest

from cliente import consultar_modelo


def test_consultar_modelo_convierte_error():
    error_simulado = TimeoutError("simulado")

    with patch("cliente.con_reintento", side_effect=error_simulado):
        with pytest.raises(RuntimeError):
            consultar_modelo("pregunta de prueba")
```

`side_effect` hace que el mock **lance** esa excepción al ser llamado, en vez de devolver un valor.

**`registrar_costo` sin ningún mock**, porque no toca la red:

```python
import cliente


def test_registrar_costo_acumula():
    cliente.costo_total_sesion = 0
    respuesta_falsa = {"usageMetadata": {"totalTokenCount": 1000}}
    costo = cliente.registrar_costo(respuesta_falsa)

    assert costo == cliente.COSTO_POR_1000_TOKENS
    assert cliente.costo_total_sesion == cliente.COSTO_POR_1000_TOKENS
```

Con 1000 tokens, el costo es exactamente `COSTO_POR_1000_TOKENS`, así que la comparación con `==` no tiene problemas de decimales.

### Que una prueba no contamine a la siguiente

`costo_total_sesion` es compartida: si una prueba la deja distinta de cero, otra puede fallar (o pasar por la razón equivocada). En vez de reiniciarla a mano en cada prueba, un **fixture con `autouse=True`** lo hace solo antes de cada una:

```python
import pytest

import cliente


@pytest.fixture(autouse=True)
def reiniciar_costo_total():
    cliente.costo_total_sesion = 0
    yield
```

Todo lo que va antes del `yield` corre antes de cada prueba; lo que va después, al terminar.

### Cómo se prueba

```bash
pytest test_cliente.py -v
# si "pytest" no se reconoce:
python -m pytest test_cliente.py -v
```

```text
test_cliente.py::test_enviar_peticion_credencial_invalida PASSED
test_cliente.py::test_enviar_peticion_limite_de_uso PASSED
test_cliente.py::test_enviar_peticion_exito PASSED
test_cliente.py::test_con_reintento_agota_intentos PASSED
test_cliente.py::test_con_reintento_no_reintenta_value_error PASSED
test_cliente.py::test_registrar_costo_acumula PASSED
test_cliente.py::test_consultar_modelo_convierte_error PASSED

======================== 7 passed in 0.14s ========================
```

Si la suite tarda varios segundos, probablemente alguna prueba se saltó el mock y está llamando a la API o durmiendo de verdad.

### Entrega (como la pide el curso)

```bash
git add test_cliente.py requirements.txt
git commit -m "agrega suite de pruebas unitarias del cliente modular"
git push
```

### Errores frecuentes

- **Estado compartido entre pruebas** (`costo_total_sesion`).
- **Olvidar `pytest` en `requirements.txt`**: en tu equipo corre, pero quien clone el proyecto no lo tiene.
- **Probar el mock en vez del código**: si la prueba solo confirma que el mock devuelve lo que tú configuraste, sin pasar por `cliente.py`, no prueba nada.
