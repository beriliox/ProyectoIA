# Salida de `dataset_tuning.py` (2026-11-20)

**Tarea:** clasificar cada mensaje del usuario en un trámite fijo y devolver siempre el JSON `{"tramite": ..., "accion": ...}`. Es una tarea de formato consistente; la información la sigue entregando el RAG (colección `asistente_social`).
**SDK:** `google-genai` 2.30.1. No se llama a la API.

## SDK (paso 0, igual que `tuning_opciones.py`)

- Modos: `TUNING_MODE_FULL`, `TUNING_MODE_PEFT_ADAPTER` (además de `UNSPECIFIED`).
- Tamaños de adapter: ONE, TWO, FOUR, EIGHT, SIXTEEN, THIRTY_TWO.
- `epoch_count`, `learning_rate_multiplier` y `batch_size` existen. `batch_size` solo aplica a modelos OSS.

## Pruebas de la actividad

| Prueba | Resultado |
|---|---|
| 1. Balance sin categorías dominantes | ✅ nota 3, fuera_de_alcance 3, fonasa 2, registro_social 2, ingreso 2, solicitud 2 |
| 2. `validar_dataset` devuelve lista vacía | ✅ 14 ejemplos, 0 problemas |
| 3. Detecta errores puestos a propósito | ✅ `text_input` duplicado, clave `accion` faltante, comillas simples (JSON inválido) |
| 4. (Opcional) Envío con `client.tunings.tune` | ⏭️ No se ejecutó: puede generar costo. Quedan armados `TuningDataset` y `CreateTuningJobConfig` |

## Cuidados

- Ningún `text_input` contiene RUT ni datos personales. El mensaje que pide guardar un RUT se clasifica como `nota` con acción de rechazo.
- Ningún `output` contiene montos ni tramos, solo categoría y acción.
