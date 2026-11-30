# Bloque 30: decisión fundamentada de estrategia de personalización

Clase del 19 de noviembre de 2026. Esta guía explica el Bloque 30 del curso (Módulo 2, "Decisión fundamentada de estrategia de personalización"), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Lo que cuesta personalizar: datos, infraestructura, tiempo | [20438](https://learning-pro.skillnest.com/mod/page/view.php?id=20438) |
| 2 | Cómo comparar estrategias de personalización para tu caso | [20439](https://learning-pro.skillnest.com/mod/page/view.php?id=20439) |
| 3 | Redacta tu decisión de personalización fundamentada [Actividad core] | [20440](https://learning-pro.skillnest.com/mod/page/view.php?id=20440) |

**Este bloque sí tiene entrega:** `decision_personalizacion.md`, generado con `decision.py` y completado a mano, con su commit. **Cierra la Unidad 2.6.** No usa la API: es un documento de decisión, no una ejecución. El siguiente es el Bloque 31, que abre la Unidad 2.7 (logging y trazabilidad).

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

El Bloque 28 midió lo que cuesta un RAG. Personalizar con fine-tuning o PEFT tiene otra estructura de costo, y este bloque la convierte en un método de decisión repetible.

| Lección | Qué aporta | Lo nuevo de verdad |
|---|---|---|
| 1 | Los tres costos de personalizar | Estimar horas de etiquetado, leer las estadísticas reales de un trabajo de tuning |
| 2 | Un método puntuable | `recomendar_estrategia` con cinco preguntas, el bug del empate y el análisis de sensibilidad |
| 3 | Actividad: tu decisión por escrito | `decision.py` genera el esqueleto de `decision_personalizacion.md`; tú lo completas |

---

## 2. Lección 1: lo que cuesta personalizar

### Datos: no es juntarlos, es etiquetarlos bien

RAG no exige datos etiquetados: se indexa lo que ya existe. Fine-tuning y PEFT sí: cada ejemplo necesita la salida exacta. **Ese etiquetado es trabajo humano y no aparece en ninguna factura de la API.**

- **Etiquetar mal es peor que no etiquetar.** Dos ejemplos casi iguales con etiquetas distintas le enseñan al modelo a ser inconsistente, justo lo que el tuning debía resolver.
- **El balance es parte del costo.** Conseguir ejemplos de las categorías raras cuesta más que sumar ejemplos de la que ya sobra.

### Estimar el costo humano

```python
def estimar_costo_de_etiquetar(num_ejemplos, minutos_por_ejemplo, costo_por_hora):
    horas = (num_ejemplos * minutos_por_ejemplo) / 60
    costo = horas * costo_por_hora
    return horas, costo


# el dataset de 8 ejemplos del Bloque 29, a 5 minutos por ejemplo bien etiquetado
horas, costo = estimar_costo_de_etiquetar(8, 5, 25)
print(f"{horas:.2f} horas, aprox ${costo:.2f}")

# el mismo calculo, para un dataset de produccion de 200 ejemplos
horas2, costo2 = estimar_costo_de_etiquetar(200, 5, 25)
print(f"{horas2:.2f} horas, aprox ${costo2:.2f}")
print(f"factor de crecimiento en horas: {horas2 / horas:.1f}x, para 25x mas ejemplos")
```

```text
0.67 horas, aprox $16.67
16.67 horas, aprox $416.67
factor de crecimiento en horas: 25.0x, para 25x mas ejemplos
```

El crecimiento es lineal; lo que sorprende es la magnitud. 8 ejemplos son 40 minutos; 200 son más de dos jornadas completas.

### Mini-ejercicio: 500 ejemplos

500 ejemplos a 4 minutos, a 20 dólares la hora, más una segunda revisión de 2 minutos para el 20% de los ejemplos:

```python
horas_base, costo_base = estimar_costo_de_etiquetar(500, 4, 20)
horas_rev, costo_rev = estimar_costo_de_etiquetar(500 * 0.20, 2, 20)

total_horas = horas_base + horas_rev
total_costo = costo_base + costo_rev
jornadas = total_horas / 8
```

```text
etiquetado base: 33.33 horas, aprox $666.67
segunda revision: 3.33 horas, aprox $66.67
total: 36.67 horas, aprox $733.33
jornadas de 8 horas: 4.6
```

La revisión parece un detalle, pero suma más de tres horas y cerca del 10% del costo. **Estas partidas chicas son las que quedan fuera de la primera estimación.**

### Infraestructura: qué queda corriendo después

| | RAG | PEFT / fine-tuning |
|---|---|---|
| **Al servir** | Deja un servicio: el vector store debe seguir disponible, respaldado y actualizado | Nada adicional: el modelo afinado se llama como cualquier otro de la API |
| **Al entrenar** | Nada especial | Necesita GPU o TPU. La API gestionada de Gemini lo abstrae; con pesos abiertos, esa infraestructura sería tuya |

### Cómputo: la API lo informa

En el Bloque 28 se aproximaban tokens contando caracteres. En tuning, la API devuelve la cuenta exacta cuando el trabajo corrió:

```python
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

# el valor de trabajo.name que guardaste al enviar tu trabajo en la lección anterior
nombre_trabajo = "NOMBRE_DE_TU_TRABAJO"

try:
    trabajo = client.tunings.get(name=nombre_trabajo)
except Exception as error:
    raise SystemExit(f"No se pudo consultar el trabajo de tuning: {error}")

if trabajo.tuning_data_stats is None or trabajo.tuning_data_stats.supervised_tuning_data_stats is None:
    raise SystemExit("El trabajo todavía no tiene estadísticas de datos. Espera a que termine y vuelve a ejecutar.")

stats = trabajo.tuning_data_stats.supervised_tuning_data_stats

print("ejemplos usados:", stats.tuning_dataset_example_count)
print("ejemplos truncados:", stats.total_truncated_example_count)
print("tokens facturables totales:", stats.total_billable_token_count)
print("caracteres facturables totales:", stats.total_billable_character_count)
print("pasos de entrenamiento:", stats.tuning_step_count)
```

```text
ejemplos usados: 7
ejemplos truncados: 0
tokens facturables totales: 1540
caracteres facturables totales: 5800
pasos de entrenamiento: 35
```

Los valores son ilustrativos y solo se obtienen si enviaste un trabajo (opcional en el Bloque 29). Comprobado en local: todos los campos existen en `types.SupervisedTuningDataStats` de `google-genai` 2.30.1.

**⚠️ Ejemplos truncados.** Si `total_truncated_example_count` es mayor que cero, algunos ejemplos eran demasiado largos y la API los recortó **sin dar error**. Un dataset que "se envió bien" puede estar entrenando con menos de lo que escribiste. Dos campos más ayudan a verlo:

| Campo | Qué dice |
|---|---|
| `dropped_example_reasons` | Por qué se recortó cada ejemplo de `truncated_example_indices` |
| `total_tuning_character_count` frente a `total_billable_character_count` | Si el primero es mayor, parte de lo enviado no se usó |

### Tiempo: iterar es mucho más lento

| Cambio | Tiempo para ver el efecto |
|---|---|
| Ajustar un prompt | Instantáneo |
| Agregar un documento al RAG | Segundos a minutos (indexar no reentrena) |
| Un trabajo de fine-tuning o PEFT | Minutos a horas por intento, y cada intento consume cómputo real |

**Con RAG se puede iterar rápido y a ciegas; con tuning, cada intento se planifica:** validar el dataset antes de enviarlo (Bloque 29) y saber qué métrica se va a mirar.

### Resumen

| Dimensión | RAG | Fine-tuning / PEFT |
|---|---|---|
| **Datos** | Sin etiquetar: indexas lo que tienes | Cada ejemplo con su salida exacta; trabajo humano sin factura |
| **Infraestructura** | Vector store disponible, respaldado y al día | Sin base de datos extra para servir; el entrenamiento lo abstrae la API |
| **Cómputo** | Por consulta (Bloque 28) | Tokens facturables exactos al terminar el trabajo |
| **Tiempo** | Segundos a minutos | Minutos a horas por intento |
| **Riesgo principal** | Mantener el índice al día | Etiquetas inconsistentes y truncado silencioso |

### Si algo no sale como esperabas

- **`total_truncated_example_count` > 0:** acorta tú los ejemplos más largos, en vez de dejar que la API decida dónde cortar.
- **`tuning_step_count` más bajo de lo esperado:** los pasos dependen de las épocas, la cantidad de ejemplos y el batch. Más épocas sobre pocos datos no reemplaza tener más datos.

---

## 3. Lección 2: comparar estrategias

Los tres costos se convierten en cinco preguntas que suman puntos. Solo Python estándar, sin instalar nada. Los bloques son acumulativos y van en `comparar_estrategias.py`.

### Las cinco preguntas

| Clave | Si es `True` | Por qué |
|---|---|---|
| `informacion_cambia_seguido` | RAG +3 | El de mayor peso: ninguna otra técnica actualiza conocimiento sin reentrenar |
| `problema_de_formato_o_tono` | PEFT +2, fine-tuning +1 | Ambas resuelven comportamiento; PEFT es más barato |
| `dataset_grande_y_de_calidad` | Fine-tuning +2, PEFT +1 | El fine-tuning completo necesita más datos para no sobreajustar |
| `presupuesto_limitado_o_iterar_rapido` | RAG +2, PEFT +1 | Iteran más rápido que un fine-tuning completo |
| `necesita_multiples_variantes` | PEFT +2 | Cada adapter es chico |

### La primera versión y su bug

```python
def recomendar_estrategia(respuestas):
    puntos = {"RAG": 0, "Fine-tuning completo": 0, "PEFT": 0}

    if respuestas["informacion_cambia_seguido"]:
        puntos["RAG"] += 3
    if respuestas["problema_de_formato_o_tono"]:
        puntos["PEFT"] += 2
        puntos["Fine-tuning completo"] += 1
    if respuestas["dataset_grande_y_de_calidad"]:
        puntos["Fine-tuning completo"] += 2
        puntos["PEFT"] += 1
    if respuestas["presupuesto_limitado_o_iterar_rapido"]:
        puntos["RAG"] += 2
        puntos["PEFT"] += 1
    if respuestas["necesita_multiples_variantes"]:
        puntos["PEFT"] += 2

    ganador = max(puntos, key=puntos.get)
    return puntos, ganador


# caso: clasificador de errores del cliente (Bloque 29)
respuestas_caso2 = {
    "informacion_cambia_seguido": False,
    "problema_de_formato_o_tono": True,
    "dataset_grande_y_de_calidad": True,
    "presupuesto_limitado_o_iterar_rapido": False,
    "necesita_multiples_variantes": False,
}
puntos2, ganador2 = recomendar_estrategia(respuestas_caso2)
print("caso 2:", puntos2, "-> recomendacion:", ganador2)
```

```text
caso 2: {'RAG': 0, 'Fine-tuning completo': 3, 'PEFT': 3} -> recomendacion: Fine-tuning completo
```

**Fine-tuning y PEFT empataron en 3, pero la función devolvió un ganador.** `max(puntos, key=puntos.get)` devuelve la **primera** clave con el valor máximo, y los diccionarios conservan el orden de inserción. Fine-tuning "ganó" por estar antes en el diccionario, no por puntaje.

### La versión corregida: reportar los empates

```python
def recomendar_estrategia(respuestas):
    puntos = {"RAG": 0, "Fine-tuning completo": 0, "PEFT": 0}

    # ... los mismos cinco if ...

    # puntos.values() son solo los puntajes; max() toma el mayor
    maximo = max(puntos.values())
    # para cada par (tecnica, puntaje), guarda la tecnica si su puntaje es el maximo
    ganadoras = [tecnica for tecnica, p in puntos.items() if p == maximo]
    return puntos, ganadoras
```

```text
caso 2: {'RAG': 0, 'Fine-tuning completo': 3, 'PEFT': 3}
candidatas empatadas: ['Fine-tuning completo', 'PEFT']
```

**El empate es información real.** El puntaje no lo resuelve; lo resuelven los costos de la lección 1. Con un dataset chico o mediano, PEFT gana casi siempre; con miles de ejemplos y presupuesto, el fine-tuning completo puede justificarse. La función acota las opciones; la decisión la tomas tú.

### Qué tan frágil es un empate: análisis de sensibilidad

Se recalcula invirtiendo una respuesta a la vez:

```python
for clave in respuestas_caso2:
    variante = dict(respuestas_caso2)
    variante[clave] = not variante[clave]
    puntos_v, ganadoras_v = recomendar_estrategia(variante)
    cambio = "CAMBIA" if set(ganadoras_v) != set(ganadoras2) else "igual"
    print(f"{clave} -> {not respuestas_caso2[clave]}: {ganadoras_v}  [{cambio}]")
```

```text
informacion_cambia_seguido -> True: ['RAG', 'Fine-tuning completo', 'PEFT']  [CAMBIA]
problema_de_formato_o_tono -> False: ['Fine-tuning completo']  [CAMBIA]
dataset_grande_y_de_calidad -> False: ['PEFT']  [CAMBIA]
presupuesto_limitado_o_iterar_rapido -> True: ['PEFT']  [CAMBIA]
necesita_multiples_variantes -> True: ['PEFT']  [CAMBIA]
```

Las cinco respuestas cambian el resultado: en un caso empatado, cualquier variación lo inclina. **Ante un empate, revisa primero la pregunta en la que más dudaste.**

### Un caso sin empate

El bot de atención al cliente del Bloque 29 (política que cambia, tono consistente, sin dataset grande, iteración rápida):

```text
caso 1: {'RAG': 5, 'Fine-tuning completo': 1, 'PEFT': 3}
candidatas empatadas: ['RAG']
```

Coincide con el análisis cualitativo del Bloque 29: RAG para la política, combinado con PEFT para el tono. El puntaje no reemplaza el análisis, lo confirma.

Todas las salidas de esta lección se comprobaron en local.

### Si algo no sale como esperabas

- **Todo da 0:** se pasaron strings como `"si"` en vez de `True`/`False`. Cualquier string no vacío es verdadero en un `if`, así que el error no avisa.
- **Empate a tres bandas:** no es un bug; el caso necesita más análisis cualitativo.
- **`NameError: respuestas_caso2`:** bloques ejecutados fuera de orden.

---

## 4. Lección 3: la actividad

Aplicar el método a tu proyecto y redactar un documento corto que fundamente la técnica elegida. No usa la API. Los dos pasos van en un solo `decision.py`; al ejecutarlo se crea `decision_personalizacion.md`.

### Paso 1: responder con evidencia

Cada `True` o `False` debe apoyarse en un dato del proyecto, no en una impresión. Los umbrales son orientativos del curso; si usas otro, anótalo y justifícalo:

| Clave | `True` si... | Cómo comprobarlo |
|---|---|---|
| `informacion_cambia_seguido` | El contenido cambia al menos una vez al mes | Contar cuántas fuentes cambiaron en los últimos 3 meses |
| `problema_de_formato_o_tono` | En 20 respuestas reales, 3 o más (15%) no cumplen el formato o tono | Revisar 20 respuestas con una lista fija de criterios |
| `dataset_grande_y_de_calidad` | Al menos 200 ejemplos etiquetados, y 20 al azar sin etiquetas contradictorias | Contar y revisar una muestra. Menos de 200 es `False` |
| `presupuesto_limitado_o_iterar_rapido` | Máximo 2 intentos de entrenamiento, o ver el efecto en menos de un día | Anotar cuántos entrenamientos puedes costear y cuánto puedes esperar |
| `necesita_multiples_variantes` | 2 o más versiones del modelo (por cliente, idioma o producto) | Contar las versiones de comportamiento que necesitas |

Anota junto a cada respuesta el número que la sustenta ("revisé 20 respuestas y 7 fallaron"): se usa en las secciones 1 y 4 del documento.

```python
# Tu turno: reemplaza None por True o False en cada clave
respuestas_mi_caso = {
    "informacion_cambia_seguido": None,
    "problema_de_formato_o_tono": None,
    "dataset_grande_y_de_calidad": None,
    "presupuesto_limitado_o_iterar_rapido": None,
    "necesita_multiples_variantes": None,
}

if any(valor is None for valor in respuestas_mi_caso.values()):
    raise SystemExit("Completa las cinco respuestas con True o False antes de continuar.")

puntos, ganadoras = recomendar_estrategia(respuestas_mi_caso)
print(puntos)
print("candidatas:", ganadoras)
```

`recomendar_estrategia` es la versión corregida de la lección 2.

### Paso 2: generar el esqueleto

```python
def generar_esqueleto_decision(problema, puntos, ganadoras):
    empate = len(ganadoras) > 1
    lineas = []
    lineas.append("# Decision de personalizacion")
    lineas.append("")
    lineas.append("## 1. El problema")
    lineas.append(problema)
    lineas.append("")
    lineas.append("## 2. Resultado del metodo de decision")
    for tecnica, p in sorted(puntos.items(), key=lambda x: -x[1]):
        lineas.append(f"- {tecnica}: {p} puntos")
    if empate:
        lineas.append("")
        lineas.append(f"**Empate entre: {', '.join(ganadoras)}**")
    lineas.append("")
    lineas.append("## 3. Tecnica elegida y por que")
    if empate:
        lineas.append(
            "[COMPLETAR: el puntaje no resolvio el empate solo -- "
            "justifica aqui con criterio propio]"
        )
    else:
        lineas.append(f"[COMPLETAR: por que {ganadoras[0]} responde mejor a este caso]")
    lineas.append("")
    lineas.append("## 4. Que necesitarias para ejecutarla")
    lineas.append(
        "[COMPLETAR: corpus faltante, o cantidad de ejemplos etiquetados que faltan]"
    )
    return "\n".join(lineas)


esqueleto = generar_esqueleto_decision(
    "El clasificador de errores del cliente no responde con un formato consistente.",
    puntos,
    ganadoras,
)
print(esqueleto)

with open("decision_personalizacion.md", "w", encoding="utf-8") as f:
    f.write(esqueleto)
```

Con el caso del clasificador de errores, el esqueleto queda así:

```markdown
# Decision de personalizacion

## 1. El problema
El clasificador de errores del cliente no responde con un formato consistente.

## 2. Resultado del metodo de decision
- Fine-tuning completo: 3 puntos
- PEFT: 3 puntos
- RAG: 0 puntos

**Empate entre: Fine-tuning completo, PEFT**

## 3. Tecnica elegida y por que
[COMPLETAR: el puntaje no resolvio el empate solo -- justifica aqui con criterio propio]

## 4. Que necesitarias para ejecutarla
[COMPLETAR: corpus faltante, o cantidad de ejemplos etiquetados que faltan]
```

### Paso 3: completar a mano

El documento no necesita ser largo, necesita ser completo:

| Sección | Qué lleva |
|---|---|
| **1. El problema** | Una o dos oraciones sobre qué comportamiento o carencia se resuelve, **sin nombrar todavía ninguna técnica** |
| **2. Resultado del método** | El puntaje de las tres técnicas y cuál (o cuáles) ganó |
| **3. Técnica elegida y por qué** | Con ganador claro, una oración. Con empate, aquí decide tu criterio, apoyado en los costos de la lección 1 |
| **4. Qué necesitarías** | Con RAG, qué corpus falta indexar. Con tuning, cuántos ejemplos tienes y cuántos faltan |

**Ejemplo completo del curso (clasificador de errores):**

1. **El problema:** de 20 respuestas revisadas, 7 (35%) no traían los campos `categoria` y `accion_sugerida`. El modelo sabe qué es cada error; falla la consistencia.
2. **Resultado:** fine-tuning 3, PEFT 3, RAG 0. Empate.
3. **Técnica:** PEFT. El empate se decide por costo: etiquetar 200 ejemplos tomó unas 17 horas, y cada intento tarda de minutos a horas. Un adapter pequeño (`ADAPTER_SIZE_FOUR`) aprende el formato sin reentrenar todo. RAG se descarta: no falta información.
4. **Qué falta:** 200 ejemplos en 5 categorías; la menos representada ("cuota") tiene 12 y se quiere llegar a 30. Faltan 18 ejemplos, unas 1,5 horas. No hace falta corpus.

**Lo que debe cumplirse siempre:**

- **Las cuatro secciones, en orden.** Saltar a "elegí PEFT" sin problema ni puntaje es una afirmación, no una decisión.
- **Si hubo empate, el documento lo dice.** Presentar la primera opción como ganadora repite el bug de la lección 2.
- **La sección 4 tiene un número**, no una vaguedad.

### La sección 4 con números

| Vago (no sirve) | Con número (sí sirve) |
|---|---|
| "Tengo varios ejemplos etiquetados." | "Tengo 12 ejemplos etiquetados y necesito al menos 30 más." |
| "Faltan algunos documentos por indexar." | "Faltan 40 documentos por indexar, de un total de 120." |
| "El etiquetado va a tomar mucho tiempo." | "Etiquetar 30 ejemplos a 5 minutos cada uno son 2,5 horas." |
| "Mis datos son de buena calidad." | "Revisé 20 ejemplos al azar y ninguno tenía etiquetas contradictorias." |
| "Me falta presupuesto." | "Puedo pagar como máximo 3 intentos de entrenamiento." |

### Si algo no sale como esperabas

- **Tu caso no encaja en las cinco preguntas:** el método es un punto de partida. Documenta en la sección 3 qué preguntas no aplicaron y por qué.
- **El puntaje contradice tu intuición:** revisa si alguna respuesta estaba mal evaluada, o si tu intuición se apoyaba en un supuesto no explícito.
- **"Completa las cinco respuestas con True o False":** quedó algún `None`.

### Cómo se prueba

1. **Otra persona lee el documento sin contexto** e identifica qué técnica elegiste y por qué. Si no puede, la sección 3 no es explícita.
2. **Cambiar la respuesta más dudosa** y entender por qué el puntaje cambia como cambia.

### Entrega

```bash
git add decision_personalizacion.md
git commit -m "agrega decisión fundamentada de estrategia de personalización"
git push
```

### Errores frecuentes

| Error | Por qué importa |
|---|---|
| Elegir la técnica antes de correr el método | El método informa la decisión, no la decora |
| Copiar el ejemplo del bot o del clasificador | El documento debe salir de tu proyecto |
| Presentar un empate como si el puntaje hubiera decidido | Deshace la corrección de la lección 2 |

---

## 5. Inconsistencias del material

Revisadas en local con `google-genai` 2.30.1.

1. **Otra vez tabulaciones mezcladas con espacios** en `recomendar_estrategia`, `generar_esqueleto_decision` y el bloque de `stats`. Copiados tal cual dan `TabError`. En esta guía están reindentados. Corregidos, todos los resultados coinciden con los del curso.
2. **El método no tiene una pregunta para "al modelo le falta información estable".** RAG solo suma puntos si la información **cambia seguido** o si el presupuesto es limitado. Un corpus que casi no cambia, pero que el modelo no conoce, le da 0 puntos a RAG en la primera pregunta, aunque RAG sea la técnica correcta (el criterio central del Bloque 29 era "¿falta información?", no "¿cambia seguido?").
3. **La pregunta 4 junta dos cosas distintas:** presupuesto limitado **o** iterar rápido. Un proyecto con presupuesto pero con urgencia, y otro sin urgencia pero sin presupuesto, responden igual.
4. **La salida esperada del paso 2 no se puede obtener con el código tal cual.** Con `respuestas_mi_caso` en `None`, el paso 1 se detiene con `SystemExit` antes de llegar al esqueleto. La salida mostrada corresponde a las respuestas del caso 2.
5. **La lección 1 menciona `batch_size` para explicar los pasos de entrenamiento,** pero el Bloque 29 mostró que `batch_size` no aplica a modelos Gemini.
6. **"PEFT no necesita infraestructura aparte"** vale para el modelo afinado solo. Si se combina con RAG, como recomiendan ambos bloques, el vector store sigue siendo infraestructura a mantener.
7. **`decision_personalizacion.md` se crea donde se ejecute el script.** Si se corre desde otra carpeta, el archivo queda fuera del lugar esperado.
8. **El mensaje de commit no sigue el prefijo convencional** (`feat:`) que usa el repositorio.

---

## 6. Cómo aplicarlo a este repositorio

### El caso candidato

Es el del Bloque 29: **clasificar cada mensaje del usuario en un trámite fijo** (`fonasa`, `registro_social`, `ingreso`, `nota`, `solicitud`, `fuera_de_alcance`) con un JSON consistente. La parte de información (canales, reglas, reintentos) ya está resuelta con RAG en la colección `asistente_social`.

### Respuestas sugeridas, con la evidencia que falta

| Clave | Respuesta tentativa | Evidencia |
|---|---|---|
| `informacion_cambia_seguido` | `False` | Los trámites y reglas de `corpus_tramites.txt` son estables. El archivo es del 17 de noviembre y aún no tiene historial en git; cuando lo tenga, se verifica con `git log` |
| `problema_de_formato_o_tono` | **Por medir** | Hay que tomar 20 respuestas reales del asistente y contar cuántas no traen el formato. Si 3 o más fallan, es `True` |
| `dataset_grande_y_de_calidad` | `False` | Hoy hay 0 ejemplos etiquetados; el Bloque 29 propone unos 12. Menos de 200 es `False` |
| `presupuesto_limitado_o_iterar_rapido` | `True` | Es un proyecto de curso, sin presupuesto de entrenamiento |
| `necesita_multiples_variantes` | `False` | Un solo asistente |

Con esas respuestas, si `problema_de_formato_o_tono` resulta `True`:

```text
{'RAG': 2, 'Fine-tuning completo': 1, 'PEFT': 3}
candidatas: ['PEFT']
```

**El análisis de sensibilidad muestra que la pregunta clave es la del formato:** si resulta `False`, el resultado pasa a RAG (`{'RAG': 2, 'Fine-tuning completo': 0, 'PEFT': 1}`). Por eso hay que medirla antes de escribir el documento, no suponerla. Las otras cuatro respuestas, invertidas una a una, mantienen PEFT o pasan a RAG solo si la información empezara a cambiar seguido. Comprobado en local.

### Para la sección 4

- **Si gana PEFT:** cuántos ejemplos hay y cuántos faltan. Por ejemplo, para llegar a 10 por trámite (60 en total) a 5 minutos cada uno, son 5 horas de etiquetado. No inventes una tarifa: si la pones, anótala como supuesto.
- **Si gana RAG:** el corpus ya está indexado (14 chunks). Lo que falta es lo que la evaluación del Bloque 27 mostró: la pregunta del tramo con recall 0.67.

Recuerda la inconsistencia 2: aunque el método dé PEFT para la clasificación, RAG sigue siendo la técnica correcta para la información del asistente. El documento puede decirlo explícitamente en la sección 3.

### Entrega

Para dejarlo junto a los demás documentos del proyecto:

```bash
git add src/decision.py docs/decision_personalizacion.md
git commit -m "feat: agrega decisión fundamentada de estrategia de personalización"
```
