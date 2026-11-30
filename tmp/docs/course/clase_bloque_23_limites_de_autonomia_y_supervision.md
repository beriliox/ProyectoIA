# Bloque 23: límites de autonomía, supervisión humana y traza de decisión

Clase del 9 de noviembre de 2026. Esta guía explica el Bloque 23 del curso (Módulo 2, Unidad 2.4, "Memoria de contexto y límites de autonomía del agente"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Límites de autonomía y supervisión humana del agente | [15707](https://learning-pro.skillnest.com/mod/page/view.php?id=15707) |
| 2 | Qué revela la traza de decisión de un agente | [15708](https://learning-pro.skillnest.com/mod/page/view.php?id=15708) |
| 3 | Documenta los límites de autonomía de tu agente [Actividad core] | [15709](https://learning-pro.skillnest.com/mod/page/view.php?id=15709) |

Con este bloque **cierra la Unidad 2.4**. El siguiente es el Bloque 24, "RAG por dentro", que empieza la Unidad 2.5.

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

El agente del Bloque 22 ya busca, calcula y recuerda. Este bloque responde otra pregunta: **¿qué pasa si una herramienta hace algo que no se puede deshacer?**

| Pieza | Qué resuelve | Lección |
|---|---|---|
| Clasificar herramientas por riesgo | Decidir dónde poner controles, y dónde no | 1 |
| `esperar_aprobacion` + `registrar_aprobacion` | Un humano confirma las acciones de riesgo alto, con límite de tiempo, y queda registro | 1 |
| `registrar_traza` → `trazas_agente.jsonl` | Guardar las decisiones del agente para revisarlas después | 2 |
| `marcar_repeticiones_sospechosas` | Reducir miles de trazas a unas pocas candidatas para revisión humana | 2 |
| Documento de límites de autonomía | Juntar todo lo anterior en un documento que describa el agente **real** | 3 (actividad) |

La idea que atraviesa el bloque: con un agente, la decisión de invocar una acción **ya no la tomas tú línea por línea**, la toma el modelo en tiempo de ejecución, con margen para equivocarse.

**No hay dependencias nuevas.** Todo usa la biblioteca estándar: `select`, `sys`, `json` y `datetime`.

---

## 2. Lección 1: límites de autonomía y supervisión humana

### Qué es "autonomía"

Autonomía es **cuánto puede hacer el agente sin que nadie intervenga**.
- Una herramienta que solo consulta, si se elige mal, en el peor caso da una respuesta inútil.
- Una herramienta que genera un reembolso, envía un correo o modifica un registro tiene consecuencias reales si el agente la invoca por error o con argumentos equivocados.

### Tres niveles de riesgo

| Nivel | Tipo | Ejemplos | Peor caso |
|---|---|---|---|
| 🟢 Bajo | Solo lectura | Consultar, buscar, calcular | Una respuesta equivocada, sin daño real |
| 🟡 Medio | Escritura reversible | Actualizar una preferencia, guardar una nota | Un error que se corrige después, con costo de tiempo |
| 🔴 Alto | Escritura irreversible o con impacto económico | Reembolsar, enviar un correo, cancelar un pedido | Un daño que no siempre se puede deshacer y con costo directo |

### Supervisión humana: aprobar antes de ejecutar

La forma más simple es pedir confirmación **dentro de la herramienta**:

```python
from langchain_core.tools import tool

@tool
def generar_reembolso(numero_pedido: str, monto: float) -> str:
    """Genera un reembolso para un pedido. Acción irreversible:
    requiere aprobación humana antes de ejecutarse."""
    aprobado = input(
        f"El agente quiere reembolsar ${monto} para el pedido {numero_pedido}. ¿Aprobar? (s/n): "
    )
    if aprobado.strip().lower() != "s":
        return "Reembolso no aprobado por el supervisor humano."

    # ... lógica real del reembolso ...

    return f"Reembolso de ${monto} generado para el pedido {numero_pedido}."
```

- **El agente sigue decidiendo cuándo conviene** reembolsar, pero ya no decide si se ejecuta sin confirmación.
- **Si se rechaza, devuelve un texto, no una excepción.** Es la misma regla del Bloque 21: el agente puede seguir razonando con esa observación.
- **`input()` es la versión de consola.** En un sistema real, la aprobación llega desde una interfaz aparte, como un panel de aprobaciones o una notificación.

### Límite de tiempo: si nadie responde, **no** se aprueba

`input()` espera para siempre. Con `select.select()` la espera tiene un límite:

```python
import select
import sys

def esperar_aprobacion(mensaje: str, tiempo_limite_segundos: int = 300) -> bool:
    print(mensaje)
    listo, _, _ = select.select([sys.stdin], [], [], tiempo_limite_segundos)
    if not listo:
        return False  # sin respuesta a tiempo
    respuesta = sys.stdin.readline()
    return respuesta.strip().lower() == "s"
```

- **El valor por defecto es lo más importante.** Ante un timeout, la opción segura es "no aprobado". Un timeout que ejecuta la acción anula el sentido de supervisar.
- **`select()` sobre `stdin` solo funciona en Linux y macOS.** En Windows solo sirve con sockets; la alternativa es un hilo con un `threading.Event`.

### No todo necesita supervisión

Si pides aprobación para todo, quien aprueba deja de leer y termina aprobando por costumbre.
- **Reserva la aprobación para las herramientas de riesgo alto.**
- **Las de riesgo bajo y medio se ejecutan directo** y se revisan después con la traza (lección 2).

### Registrar la decisión, se apruebe o no

Sin registro, no hay forma de responder "¿quién aprobó este reembolso?":

```python
from datetime import datetime

registro_aprobaciones = []

def registrar_aprobacion(herramienta: str, argumentos: dict, aprobado: bool) -> None:
    registro_aprobaciones.append({
        "herramienta": herramienta,
        "argumentos": argumentos,
        "aprobado": aprobado,
        "momento": datetime.now().isoformat(),
    })
```

La herramienta final usa `esperar_aprobacion` en vez de `input()`, y registra **siempre**, antes de decidir:

```python
@tool
def generar_reembolso(numero_pedido: str, monto: float) -> str:
    """Genera un reembolso para un pedido. Acción irreversible:
    requiere aprobación humana antes de ejecutarse."""
    mensaje = f"El agente quiere reembolsar ${monto} para el pedido {numero_pedido}. ¿Aprobar? (s/n): "
    aprobado = esperar_aprobacion(mensaje)
    registrar_aprobacion(
        herramienta="generar_reembolso",
        argumentos={"numero_pedido": numero_pedido, "monto": monto},
        aprobado=aprobado,
    )

    if not aprobado:
        return "Reembolso no aprobado por el supervisor humano."

    return f"Reembolso de ${monto} generado para el pedido {numero_pedido}."
```

El curso lo junta en `agente_supervision.py`, que se ejecuta con `python agente_supervision.py` desde una terminal real y prueba la herramienta sin agente:

```python
if __name__ == "__main__":
    resultado = generar_reembolso.invoke({"numero_pedido": "PED789", "monto": 1500.0})
    print(resultado)
    print("registro:", registro_aprobaciones)
```

```
El agente quiere reembolsar $1500.0 para el pedido PED789. ¿Aprobar? (s/n): s
Reembolso de $1500.0 generado para el pedido PED789.
registro: [{'herramienta': 'generar_reembolso', 'argumentos': {'numero_pedido': 'PED789', 'monto': 1500.0}, 'aprobado': True, 'momento': '...'}]
```

Si respondes "n" o no respondes a tiempo, la respuesta es "Reembolso no aprobado por el supervisor humano." y en el registro solo cambia `aprobado`, que queda en `False`.

### Problemas frecuentes

| Síntoma | Causa |
|---|---|
| La consola se queda esperando | Es el comportamiento de `input()` sin límite. Para procesos desatendidos, usa `esperar_aprobacion` |
| `EOFError: EOF when reading a line` | No hay entrada estándar: entrada redirigida desde un archivo vacío o un notebook no interactivo. `input()` falla de inmediato |
| El timeout no se cumple | Estás en Windows: `select()` no funciona sobre `stdin` |
| `aprobado` no coincide con lo que escribiste | Compara contra `"s"` después de `.strip().lower()` |

---

## 3. Lección 2: qué revela la traza de decisión

En el Bloque 21, `intermediate_steps` servía para verificar **en el momento** qué herramienta se eligió. Aquí la misma traza se **guarda para revisarla después**: `verbose=True` imprime en una consola que se cierra al terminar el programa.

### `registrar_traza`: una línea JSON por interacción

```python
import json
from datetime import datetime, timezone

def registrar_traza(session_id: str, entrada: str, resultado: dict) -> None:
    """Guarda una interacción del agente como una línea JSON en trazas_agente.jsonl."""
    registro = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "entrada": entrada,
        "acciones": [
            {
                "herramienta": accion.tool,
                "argumentos": accion.tool_input,
                "observacion": observacion,
            }
            for accion, observacion in resultado.get("intermediate_steps", [])
        ],
        "respuesta_final": resultado["output"],
    }

    with open("trazas_agente.jsonl", "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
```

- **`.get("intermediate_steps", [])`:** si el `AgentExecutor` no tiene `return_intermediate_steps=True`, `acciones` queda vacía en vez de lanzar `KeyError`.
- **`encoding="utf-8"` y `ensure_ascii=False`:** los acentos se guardan legibles y no fallan en sistemas con otra codificación por defecto.
- **Formato JSONL:** cada registro ocupa **una sola línea**. Es la misma idea de `registrar_costo` del Módulo 2, aplicada a decisiones en vez de costos.

Una línea real, indentada para leerla mejor:

```json
{
  "timestamp": "2026-09-22T01:20:29.543966+00:00",
  "session_id": "cliente_123",
  "entrada": "¿Cuánto es 340 más 215?",
  "acciones": [
    {"herramienta": "calcular", "argumentos": {"expresion": "340 + 215"}, "observacion": "555"}
  ],
  "respuesta_final": "340 más 215 es 555."
}
```

### Tres patrones sospechosos

| Patrón | Qué puede indicar |
|---|---|
| 🔄 La misma herramienta varias veces seguidas, con argumentos parecidos | El agente no avanza, o una observación ambigua lo hace reintentar |
| 🛡️ Una herramienta de riesgo alto **sin** registro de aprobación | El flujo de supervisión no está funcionando |
| 🧩 Una respuesta final que no coincide con ninguna observación | El agente inventó algo que ninguna herramienta le devolvió |

### Cuántas trazas revisar

- **Una muestra pequeña cada semana**, con la misma lógica de muestreo del Módulo 2 (`peores_casos[:5] + peores_casos[-5:]`).
- **Todas las trazas que usaron una herramienta de riesgo alto**, no solo una muestra.

La traza es como **el registro de vuelo de un avión**: no evita que algo salga mal, pero explica qué pasó. **Complementa** las pruebas y los límites de la lección 1; no los reemplaza.

### Automatizar la primera pasada

```python
def marcar_repeticiones_sospechosas(archivo: str = "trazas_agente.jsonl") -> None:
    """Marca las sesiones donde la misma herramienta se invocó dos veces seguidas:
    un candidato a revisar a mano, no una conclusión definitiva."""
    try:
        with open(archivo, encoding="utf-8") as f:
            registros = [json.loads(linea) for linea in f]
    except FileNotFoundError:
        print(f"No se encontró '{archivo}'. Corre registrar_traza al menos una vez antes de revisar repeticiones.")
        return

    for registro in registros:
        herramientas = [a["herramienta"] for a in registro.get("acciones", [])]
        for i in range(1, len(herramientas)):
            if herramientas[i] == herramientas[i - 1]:
                print(f"Revisar: {registro['session_id']} usó '{herramientas[i]}' dos veces seguidas")
                break
```

```
Revisar: cliente_456 usó 'buscar_en_documentacion' dos veces seguidas
```

- **Compara cada herramienta con la anterior.** Así detecta repeticiones *consecutivas*. Usar una herramienta dos veces en momentos distintos de la conversación no es sospechoso.
- **Compara solo el nombre, no los argumentos.** Dos `calcular` seguidos con expresiones distintas también se marcan. Es un falso positivo aceptado.
- **El script no decide si algo está mal.** Solo reduce el volumen; **el criterio sigue siendo humano**.

### Problemas frecuentes

| Síntoma | Causa |
|---|---|
| `FileNotFoundError: [Errno 2] No such file or directory` | `registrar_traza` todavía no se ejecutó en ese directorio |
| `KeyError: 'session_id'` o `'herramienta'` | Una línea fue editada a mano o generada por otro código |
| `json.decoder.JSONDecodeError` | Una línea quedó a medio escribir o se rompió a mano |
| Acentos corruptos | Otra herramienta abrió el archivo sin `encoding="utf-8"` |

---

## 4. Lección 3: la actividad [Core]

### Qué se pide

Un documento en Markdown con los **límites de autonomía de tu agente**, en el mismo espíritu del documento de límites del pipeline del Módulo 2. Debe describir el agente **que realmente construiste y corriste**, respaldado por una traza real.

| Sección | Qué incluir |
|---|---|
| 🛡️ Herramientas y nivel de riesgo | Cada herramienta clasificada como bajo, medio o alto, **con la consecuencia concreta** que justifica el nivel |
| 👤 Herramientas que requieren aprobación humana | Cuáles y por qué, según su riesgo particular, **no una regla igual para todas** |
| 🔍 Revisión de trazas | Frecuencia y qué patrones de la lección 2 se buscan |
| 🚨 Comportamiento inesperado | Un plan **concreto y en orden**: desactivar la herramienta, revisar el prompt, ajustar la descripción. No basta con "investigarlo" |

### Plantilla

```markdown
# Límites de autonomía: [nombre de tu agente]

## Herramientas y nivel de riesgo

- nombre_herramienta: [bajo / medio / alto] ([por qué])

## Herramientas que requieren aprobación humana

- nombre_herramienta: [motivo de la aprobación]

## Revisión de trazas

- Frecuencia: [por ejemplo, semanal, o cada N interacciones]
- Qué se busca: [patrones del Bloque 23 que aplican a este agente]

## Qué hacer ante un comportamiento inesperado

- [pasos concretos, en orden]
```

Ejemplo de la primera sección, para el agente de envíos:

```markdown
## Herramientas y nivel de riesgo

- consultar_estado_envio_con_historial: bajo (solo lee información, no modifica nada)
- calcular_costo_envio: bajo (solo calcula, no ejecuta ninguna acción externa)
- generar_reembolso: alto (mueve dinero de forma irreversible; requiere aprobación humana)
```

La justificación no puede ser "porque sí": cada nivel va atado a una consecuencia concreta.

### Verificar el documento contra el código

Cada herramienta que el documento marque como "requiere aprobación" debe llamar de verdad a la función de aprobación:

```bash
grep -n "esperar_aprobacion(" mi_agente.py
```

```
9:def esperar_aprobacion(
42:    aprobado = esperar_aprobacion(mensaje)
```

- **Aparecen la definición y cada llamada.** Confirma que hay una llamada dentro de **cada** herramienta marcada como de riesgo alto.
- **Sin salida no es un error de `grep`:** significa que no hay coincidencias. Revisa el nombre de la función, la ruta del archivo, o si de verdad falta la aprobación.

### Verificar la traza

Corre el agente con al menos una entrada por nivel de riesgo, y después:

```bash
wc -l trazas_agente.jsonl
grep -c '"herramienta": "generar_reembolso"' trazas_agente.jsonl
```

```
2 trazas_agente.jsonl
1
```

Si alguno da `0`, o el archivo no existe, el agente todavía no corrió con `registrar_traza` conectado. **No documentes una traza que todavía no existe.**

### Errores frecuentes

- **Clasificar todo como riesgo alto "por las dudas".** La clasificación deja de servir para priorizar.
- **Un plan que solo dice "revisar y corregir".** Se necesitan pasos concretos y en orden.
- **Documentar el agente ideal en vez del real.** Si falta implementar la aprobación en alguna herramienta, el documento debe decirlo explícitamente.

### Entrega

```bash
git add limites_autonomia_agente.md
git commit -m "documenta los límites de autonomía del agente"
git push
```

`mi_agente.py` y `limites_autonomia_agente.md` son nombres de ejemplo: el curso pide usar los nombres reales de tu proyecto.

---

## 5. Inconsistencias del material

- **Una versión intermedia de `generar_reembolso` no tiene `@tool` ni docstring.** El bloque que la muestra con `esperar_aprobacion` y `registrar_aprobacion` pierde el decorador; el script completo sí lo tiene. En esta guía aparece con `@tool`.
- **Dos formas distintas de tomar la hora.** `registrar_aprobacion` usa `datetime.now()` (hora local, sin zona) y `registrar_traza` usa `datetime.now(timezone.utc)`. Si cruzas aprobaciones con trazas, conviene usar UTC en las dos.
- **La lección 2 pide ver la aprobación en la traza, pero nada la guarda ahí.** `registro_aprobaciones` es una lista en memoria, separada de `trazas_agente.jsonl`, y se pierde al terminar el programa. En el archivo, la aprobación solo se nota indirectamente, por el texto de la observación ("Reembolso no aprobado…"). Para detectar el patrón "riesgo alto sin aprobación" habría que guardar también `registro_aprobaciones`, o escribir `aprobado` dentro de la traza.
- **El ejemplo de traza de riesgo alto (página 3) no muestra ninguna aprobación**, por la misma razón.
- **`respuesta_final` con Gemini puede ser una lista de bloques** (`[{"type": "text", "text": ..., "extras": {"signature": ...}}]`), no un `str`. `json.dumps` no falla, pero el archivo se llena de firmas ilegibles. Conviene pasarla por `extraer_texto` (la función de `src/agente_con_memoria.py`) antes de registrarla.
- **Restos de maquetación en la página 1:** el texto menciona "Table0" y tiene bloques de código vacíos alrededor de la salida esperada.
- **El curso trata a la persona lectora en femenino una vez** ("si no estás segura"). No afecta el contenido.

---

## 6. Cómo aplicarlo a este repositorio

### En `main` (ejercicios del curso)

El agente a documentar es `src/agente_con_memoria.py` (Bloque 22). Sus dos herramientas son **de riesgo bajo**:

| Herramienta | Riesgo | Por qué |
|---|---|---|
| `consultar_tramite` | Bajo | Solo lee el diccionario `TRAMITES`; no modifica nada ni contacta a Fonasa ni al Registro Social de Hogares |
| `calcular_ingreso_por_integrante` | Bajo | Solo divide dos números; no asigna tramos ni calificaciones |

Esto tiene una consecuencia: **hoy ninguna herramienta requiere aprobación humana**, y eso **es correcto**. El error frecuente es justamente marcar todo como alto "por las dudas". El documento debe decirlo así y justificarlo.

Tienes dos caminos:

1. **Documentar el agente tal como está (recomendado y suficiente).**
   - La sección de aprobación dice "ninguna", con el motivo: el asistente solo orienta y no realiza trámites (está en sus instrucciones).
   - Igual hay que conectar `registrar_traza` después de cada `agente_con_memoria.invoke(...)`, correr el agente y verificar con `wc -l`.
   - Cuidado con los `grep`: el de `esperar_aprobacion(` no va a devolver nada, y eso es coherente con el documento. El `grep -c` se cambia a una herramienta que sí exista, por ejemplo `consultar_tramite`.
2. **Agregar una herramienta de riesgo alto para practicar la supervisión.**
   - Un ejemplo es una herramienta simulada que "envía una solicitud de actualización del Registro Social de Hogares" a nombre del ciudadano. Esa acción sería irreversible y tendría efecto fuera del asistente.
   - Debe usar `esperar_aprobacion` y `registrar_aprobacion`, y **no pedir RUT ni datos personales**.
   - Ten en cuenta que esto contradice la regla actual del prompt, "Solo orientas; no realizas trámites". Si la agregas, el documento tiene que reflejar ese cambio.

Detalles prácticos:
- **`trazas_agente.jsonl` no está ignorado por git.** `.gitignore` tiene `*.log`, pero no `*.jsonl`. Conviene agregarlo: las trazas guardan el texto que escribe cada persona, que puede incluir datos personales aunque el asistente no los pida.
- **`esperar_aprobacion` con `select()` funciona en tu macOS**, pero solo desde una terminal real, no desde un notebook ni con la entrada redirigida.
- **Nombre del documento:** la entrega del curso es un `.md` commiteado. Es un entregable de la actividad, no material de diseño. Decide tú si va al repositorio y dónde, por ejemplo `docs/limites_autonomia_agente.md`.

### En `proyecto_asistente_social` (la aplicación)

La app no usa un agente: `app/peticiones.py` enruta con dos caminos conocidos (`normativa` y `conversacional`), como recomendó el Bloque 21. Este bloque no aplica directamente.

Dos ideas que sí se pueden llevar a la app:
- **Clasificar por riesgo** cualquier acción futura que haga algo fuera de la conversación.
- **Registrar decisiones** en JSONL, igual que `registrar_traza`, sin guardar datos personales.
