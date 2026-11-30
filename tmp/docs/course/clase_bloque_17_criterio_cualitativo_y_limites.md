# Bloque 17: interpretación cualitativa y límites del pipeline

Esta guía explica el Bloque 17 del curso (Módulo 2, Unidad 2.2), que tiene tres páginas:

| Página | Tema | Enlace |
|---|---|---|
| 1 | Cuando el número no basta: criterio cualitativo | [15650](https://learning-pro.skillnest.com/mod/page/view.php?id=15650) |
| 2 | Qué documentar como límite de tu pipeline | [15651](https://learning-pro.skillnest.com/mod/page/view.php?id=15651) |
| 3 | Interpreta tus resultados y documenta sus límites **[Core]** | [15652](https://learning-pro.skillnest.com/mod/page/view.php?id=15652) |

Al final hay una sección sobre cómo aplicarlo a este repositorio.

---

## 1. El panorama general

En el Bloque 16 construiste `calcular_metricas(referencia, respuesta)`, que devuelve `precision`, `cobertura` y `f1` contando **palabras en común** entre la respuesta del modelo y una respuesta de referencia. También viste que ese número puede engañarte en tres casos:

| Modo de falla | Qué pasa | Ejemplo |
|---|---|---|
| **Sinónimos** | Una respuesta correcta, dicha con otras palabras, puntúa bajo. | "el auto es veloz" vs. "el vehículo es rápido" da 0.5 |
| **Dato equivocado** | Una fecha o cifra incorrecta es "una palabra más", así que casi no baja el puntaje. | "1989" en vez de "1991" |
| **Negación ausente** | Sacar un "no" invierte el significado, pero el puntaje casi no cambia. | "sí requiere" vs. "no requiere" |

El Bloque 17 responde dos preguntas:

1. **¿Cómo reviso a mano, de forma ordenada, los casos donde el número puede mentir?** Con una rúbrica.
2. **¿Qué hago con lo que encuentro?** Lo dejo escrito en un documento de límites, versionado junto al código.

```
resultados (Bloque 16)
   │
   ├─ ordenar por f1            → peores_casos
   │
   ├─ tomar 5 peores + 5 mejores → muestra_para_revisar
   │
   ├─ aplicar la rúbrica a mano  → revision_manual.py / .json
   │
   └─ generalizar los hallazgos  → docs/limites_metrica.md
```

---

## 2. Lección 1: criterio cualitativo

### Qué es una revisión cualitativa

Consiste en **leer** una muestra de respuestas junto a su referencia y juzgar cada una con una **rúbrica fija**, no con una impresión general. No reemplaza a `f1`, sino que lo complementa en los casos donde ya sabes que falla.

### Cuándo leer un caso en vez de confiar en su `f1`

- **F1 sospechosamente alto en una respuesta larga.** Puede repetir palabras de la referencia sin decir lo mismo (el caso de la negación).
- **F1 sospechosamente bajo en una respuesta que suena razonable.** Puede ser una paráfrasis correcta (el caso del sinónimo).
- **Cualquier respuesta con números, fechas o nombres propios**, sin importar su `f1`. La métrica no distingue un dato correcto de uno incorrecto.

### La rúbrica de tres preguntas

| Pregunta | Respuestas posibles | Qué revisa |
|---|---|---|
| **Corrección factual** | sí / no / parcialmente | ¿Todo dato verificable (fechas, nombres, cifras) coincide con la referencia? |
| **Completitud** | sí / no / parcialmente | ¿Cubre todo lo que cubre la referencia, o falta algo importante? |
| **Contradicción** | sí / no | ¿Afirma lo contrario de algo de la referencia, aunque sea en una sola palabra? |

Tres preguntas bastan. Lo importante es aplicarlas **igual en cada caso**, sin inventar el criterio sobre la marcha.

### Caso resuelto

```python
referencia = "Python fue creado en 1991 por Guido van Rossum."
respuesta = "Python fue creado en 1989 por Guido van Rossum, pensado como sucesor de ABC."
```

`f1` ≈ 0.7, un puntaje aceptable. La rúbrica dice otra cosa:

- **Corrección factual: no.** El año está mal.
- **Completitud: sí.** Cubre todo y agrega información correcta.
- **Contradicción: no.** No niega nada; da un dato equivocado.

Es justo lo que anticipaba el Bloque 16: un `f1` alto que esconde un error factual.

### Qué casos revisar

```python
peores_casos = sorted(resultados, key=lambda r: r["f1"])
muestra_para_revisar = peores_casos[:5] + peores_casos[-5:]
```

- `sorted(..., key=lambda r: r["f1"])` ordena la lista de diccionarios de menor a mayor `f1`. La `lambda` es una función de una línea que le dice a `sorted` qué valor usar para ordenar.
- `[:5]` toma los 5 primeros (los peores) y `[-5:]` los 5 últimos (los mejores). El `+` concatena ambas listas.

> **Error común:** revisar solo los casos con `f1` bajo. Te deja ciego a los **falsos positivos**, que son los más peligrosos porque el número te dice que todo está bien.

### Casos ambiguos

- Ante la duda, marca **"parcialmente"** en vez de forzar un sí o un no.
- Escribe siempre **por qué**: "parcialmente, porque menciona el dato correcto pero en un contexto confuso".
- El objetivo es que **tú mismo**, revisando el mismo caso dos veces, llegues a una conclusión parecida.

### Ejercicio de la lección

```python
referencia = "El equipo ganó el partido por 3 goles a 1, en su estadio local."
respuesta = "El equipo ganó el partido en su estadio local."
```

Solución: corrección factual **sí**, completitud **no** (falta el marcador), contradicción **no**. La métrica da `precision` 1.0, `cobertura` 0.643 y `f1` 0.783: un puntaje alto para una respuesta que omite el dato más importante.

### Errores típicos

- **`KeyError: 'f1'`**: algún diccionario de `resultados` no tiene la métrica. Revisa que lo hayas construido con `{"consulta": ..., "respuesta": ..., **metricas}`. El `**` copia todas las claves de `metricas` dentro del nuevo diccionario.
- **Casos duplicados con menos de 10 resultados**: si `resultados` tiene, por ejemplo, 6 elementos, `[:5]` y `[-5:]` se solapan y los del medio aparecen dos veces. Con pocos resultados, usa un corte más chico como `[:3] + [-3:]`.

---

## 3. Lección 2: qué documentar como límite

### Por qué

Es común documentar **qué hace** un pipeline y poco común documentar **qué no puede medir**. Quien herede el proyecto (o tú en unos meses) va a confiar en `f1` justo donde no debería. Un número sin sus límites documentados genera una confianza que no está justificada.

### Las cuatro secciones obligatorias

| Sección | Contenido |
|---|---|
| **Qué mide** | Una frase. Ej.: "coincidencia de palabras entre respuesta y referencia, contando repeticiones". |
| **Modos de falla conocidos** | Una viñeta por modo de falla, cada una **con un ejemplo concreto**. |
| **Muestra revisada** | Cuántos casos leíste a mano, cómo los elegiste y la fecha. |
| **Recomendación de uso** | Cuándo basta con el número y cuándo hay que revisar a mano. Debe poder leerse sola. |

### Para quién escribes

Para alguien que **no vio tu revisión manual** y que **tiene prisa**. "Ya sabemos que falla con sinónimos" no le dice nada; "'el auto es veloz' vs. 'el vehículo es rápido' da 0.5" sí.

### Dónde vive y cómo se mantiene

- En `docs/limites_metrica.md`, en el mismo repositorio que el código, para que se note cuando quede desactualizado.
- Debe caber en una pantalla.
- En cada nueva ronda de revisión, **agrega una fecha** en "Muestra revisada" en vez de sobrescribir.
- Si encuentras un modo de falla nuevo, agrégalo **en el momento**, con su ejemplo.

Errores de Git que menciona la lección:

| Error | Causa | Solución |
|---|---|---|
| `pathspec ... did not match any files` | El archivo no existe o no estás en la raíz del repo | Crea el archivo y confirma con `pwd` |
| `not a git repository` | Estás fuera del repositorio | `git rev-parse --show-toplevel` |
| `git push` rechazado | Tu rama está atrasada respecto al remoto | `git pull` y vuelve a intentar |

---

## 4. Lección 3: la actividad [Core]

Cierra la Unidad 2.2. Hay que entregar tres cosas:

1. **Al menos 20 respuestas** generadas con `consultar_modelo`, cada una con su métrica de `calcular_metricas`, guardadas en un archivo (por ejemplo, extendiendo `resultados_metricas.json`).
2. **Al menos 10 casos revisados a mano** (los de `f1` más bajo y más alto), cada uno con la rúbrica de tres preguntas **y una nota**.
3. **`docs/limites_metrica.md`** con las cuatro secciones, escrito a partir de **tu** revisión, no copiado del ejemplo.

### Registro de la revisión manual

```python
import json

revision_manual = [
    {
        "consulta": "¿Cuándo se creó Python?",
        "f1": 0.44,
        "correccion_factual": "no",
        "completitud": "si",
        "contradiccion": "no",
        "nota": "la respuesta da un año distinto al de la referencia",
    },
]

with open("revision_manual.json", "w", encoding="utf-8") as archivo:
    json.dump(revision_manual, archivo, indent=2, ensure_ascii=False)
```

- La coma después de `"nota"` es válida en Python, pero no en JSON. Por eso el JSON se genera con `json.dump` y no se escribe a mano.
- `ensure_ascii=False` guarda las tildes y la "ñ" tal cual, en vez de convertirlas en códigos como `ñ`.
- `encoding="utf-8"` evita que las tildes se corrompan en algunos sistemas.

### Plantilla de `docs/limites_metrica.md`

```markdown
# Límites de la métrica de evaluación

## Qué mide
(una frase: qué compara la métrica y qué cuenta)

## Modos de falla conocidos
(una viñeta por caso, con un ejemplo concreto de cada uno)

## Muestra revisada
(cuántos casos revisaste a mano, y cómo los elegiste)

## Recomendación de uso
(cuándo confiar en el número solo, y cuándo revisar a mano)
```

### Del caso al documento

Un hallazgo de `revision_manual` se **generaliza** y se convierte en una línea del documento de límites:

```markdown
- Datos incorrectos (fechas) pueden puntuar moderadamente alto si el resto
  de la oración coincide. Ejemplo: "¿Cuándo se creó Python?", f1=0.44,
  año incorrecto en la respuesta.
```

Cada modo de falla del documento debe poder rastrearse hasta un caso concreto de la revisión.

### Cómo se verifica

No hay `pytest`, porque el resultado es un juicio documentado. Antes de entregar, revisa:

- [ ] ¿La muestra incluye casos de `f1` alto **y** bajo?
- [ ] ¿Cada hallazgo tiene un ejemplo concreto?
- [ ] ¿La recomendación de uso es específica de **tu** pipeline?
- [ ] ¿Cada calificación de la rúbrica tiene su nota?

### Entrega

```bash
git add resultados_metricas.json revision_manual.py docs/limites_metrica.md
git commit -m "agrega revisión y documento de límites de la métrica"
git push
```

---

## 5. Cómo aplicarlo a este repositorio

Estado actual relevante:

- `src/precision.py` ya define `calcular_metricas` y `resumir_metricas`, escribe `docs/resultados_metricas.json` y ya calcula `peores_casos` y `muestra_para_revisar` con `[:5] + [-5:]`.
- `docs/resultados_metricas.json` tiene **solo 3 resultados**, todos sobre Python (F1 0.53, 0.64 y 0.74).

Qué falta:

1. **Llegar a 20 respuestas.** Con 3 resultados, `peores_casos[:5] + peores_casos[-5:]` devuelve los mismos 3 casos **dos veces** (el error de duplicados de la lección 1).
2. **Usar el dominio del proyecto** (Fonasa y RSH) en vez de los ejemplos de Python. El análisis del proyecto ya mostró un modo de falla real: el modelo dio umbrales distintos para el tramo B ($527.200 y "≈$500.000"). Es el caso de **dato equivocado** que la rúbrica está pensada para atrapar.
3. **Escribir las referencias a partir de fuentes oficiales** (fonasa.cl, sitio del RSH). Si la referencia la inventa el modelo o se escribe de memoria, la revisión no sirve.
4. **Cuidar la cuota.** El nivel gratuito permite unas 20 peticiones diarias por modelo (ver `docs/registro_rate_limit.md`), así que generar 20 respuestas puede consumir la cuota del día. Guarda los resultados en el JSON y no los vuelvas a generar en cada ejecución.
5. **Crear `revision_manual.py` y `docs/limites_metrica.md`.**

Recomendación de uso probable para este dominio: cualquier respuesta con **montos, porcentajes del RSH, tramos o plazos** se revisa siempre a mano, porque son justo los datos que `f1` no distingue y los que más daño hacen si están mal.

---

**Siguiente:** Bloque 18, las piezas de LangChain (templates que se parametrizan), que abre la Unidad 2.3.
