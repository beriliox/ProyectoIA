# Estrategia del RAG y del corpus

Decisiones para el corpus de la base vectorial (Chroma) del asistente de orientación sobre Fonasa, el Registro Social de Hogares (RSH) y beneficios. Estado actual: `src/indexar_corpus.py` (Bloque 24), colección `asistente_social`.

## Alcance del corpus

- **El RSH es la puerta de entrada:** es el registro que ubica al hogar en un tramo de calificación socioeconómica, y muchos programas del Estado lo usan para decidir quién accede (subsidios, bonos).
- **Fonasa es el seguro público de salud:** el tramo de la persona (A, B, C o D) define cuánto paga en las atenciones. Para los tramos más bajos, la atención gratuita funciona como un beneficio.
- **Relación entre ambos:** el tramo de Fonasa depende principalmente del ingreso y la situación de la persona; el RSH, del hogar. El punto de contacto, por confirmar, sería el tramo A (personas carentes de recursos), donde Fonasa usaría la información del RSH.
  - ⚠️ **Sin verificar.** Confirmar en fonasa.cl y registrosocial.gob.cl antes de indexarlo. Esta relación es un buen caso de prueba para el RAG: "actualicé mi RSH, ¿cambia mi tramo de Fonasa?".
- **Regla:** tramos, porcentajes, montos y requisitos legales entran al corpus **solo desde fuentes oficiales**, nunca de memoria ni generados por el modelo.

## Una sola colección, con metadatos

Se usa **una sola colección** (`asistente_social`) y cada chunk se etiqueta con metadatos, en vez de una colección por institución.

**Por qué:**

- **Las preguntas cruzan instituciones.** Con colecciones separadas habría que consultar varias, juntar los resultados y reordenarlos. Con una sola, la búsqueda devuelve lo más relevante, venga de donde venga.
- **Igual se puede buscar en una sola institución** con un filtro por metadatos:
  ```python
  vectorstore.similarity_search("¿qué es el tramo A?", k=3, filter={"institucion": "fonasa"})
  ```
- **El corpus es chico** (decenas o cientos de chunks); varias colecciones no se justifican.
- **Es más fácil de mantener:** cuando cambie una norma, se borran solo esos chunks con `delete(ids=[...])` y se reindexan, sin tocar el resto (ids explícitos, Bloque 25).

**Metadatos por chunk:**

```python
{
    "institucion": "fonasa" | "rsh" | "beneficios",
    "tipo": "normativa" | "tramite" | "faq",
    "fuente": "URL oficial o nombre del documento",   # para citar la fuente en la respuesta
    "vigente_desde": "AAAA-MM-DD",                    # para saber qué revisar cuando cambie una norma
}
```

**Cuándo sí separar en colecciones** (hoy no aplica ninguno):

- **Modelos de embeddings distintos:** los vectores de modelos diferentes no se pueden comparar.
- **Permisos de acceso distintos** por colección.
- **Datos de naturaleza totalmente distinta**, por ejemplo documentación pública junto a datos de usuarios.

## Qué no va en la base vectorial

- **Datos de personas** (RUT, tramo de una persona, atenciones, datos del hogar). Un RAG recupera texto parecido a la pregunta, así que podría mostrarle a un usuario los datos de otro. Además, choca con la regla del proyecto de no manejar RUT ni datos personales.
- Si algún día se necesitan datos de un usuario, se consultan con una **herramienta con acceso controlado**, no con el RAG.
- En la base vectorial solo va **documentación pública y oficial**.

## Pendientes

1. Agregar `institucion` y `tipo` a cada documento del `CORPUS` en `src/indexar_corpus.py` (hoy solo tiene `fuente`).
2. Usar ids explícitos por documento para poder reindexar por partes.
3. Anclar `PERSIST_DIRECTORY` a la raíz del repo y agregar `cargar_vectorstore()` para el Bloque 26.
4. Reunir la normativa oficial de Fonasa y del RSH, con la URL de cada fuente, y verificar la relación entre ambos (tramo A).
