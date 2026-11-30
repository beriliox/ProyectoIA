# Salida de `registro_rag_asistente.py` (2026-11-20)

**Configuración:** colección `asistente_social` en `vectorstore/`, modelo `gemini-3.1-flash-lite`, `temperature=0`.
**Registro:** `registros_latencia_costo.jsonl` (se abre con `"a"`; crece una línea por consulta).

| Pregunta | k | embed_y_busqueda | armado_prompt | generacion | total | input | output | costo USD |
|---|---|---|---|---|---|---|---|---|
| ¿Dónde actualizo mi tramo de Fonasa? | 3 | 1071.39 ms | 0.04 ms | 2420.06 ms | 3491.49 ms | 249 | 40 | 0.000175 |
| Somos cinco en la casa, ¿cómo se saca lo que gana cada uno? | 3 | 324.74 ms | 0.04 ms | 1338.68 ms | 1663.45 ms | 235 | 41 | 0.000173 |
| ¿Qué pasa si el servicio se demora en contestar? | 3 | 331.81 ms | 0.03 ms | 5309.98 ms | 5641.81 ms | 256 | 92 | 0.000307 |
| ¿Qué pasa si el servicio se demora en contestar? | 6 | 989.91 ms | 0.04 ms | 12267.79 ms | 13257.74 ms | 393 | 98 | 0.000363 |

El costo usa las tarifas por defecto de `calcular_costo` en `registro_rag.py` (0.3 y 2.5 USD por millón de tokens). Hay que confirmarlas en la documentación oficial antes de reportarlo como costo real.

## Pruebas de la actividad

| Prueba | Resultado |
|---|---|
| 1. Al menos 3 preguntas del Bloque 27 → 3 líneas nuevas, con todas las claves | ✅ 4 líneas (3 preguntas + la repetición con k=6) |
| 2. Misma pregunta con k=3 y k=6 → `input_tokens` crece | ✅ 256 → **393** (+137). El costo sube menos (0.000307 → 0.000363) porque crecen los tokens de entrada, que son más baratos |
| 3. `generacion` es siempre la etapa más lenta | ✅ En las 4 corridas |

## Observaciones

- **La generación es el cuello de botella:** entre 1.3 s y 12.3 s. El armado del prompt es despreciable (0.04 ms).
- **La primera consulta tarda más en `embed_y_busqueda`** (1071 ms frente a unos 330 ms), por la primera conexión con la API de embeddings.
- **La corrida con k=6 tardó 13.3 s**, más del doble que con k=3, con casi la misma respuesta. Los 3 chunks extra no mejoraron la respuesta, lo que confirma que k=3 es la mejor opción (igual que en el Bloque 27).
- **El tiempo de generación varía mucho entre corridas** (1.3 s a 5.3 s con k=3). Para sacar conclusiones de latencia hacen falta varias corridas, no una.
