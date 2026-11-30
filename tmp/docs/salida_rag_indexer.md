# Salida de `src/rag_indexer.py`

Ejecución: `python3 src/rag_indexer.py` (2026-11-16)
Vector store: `vectorstore_ejemplo/` (colección por defecto)
Total de chunks: **20** (1 agregado a mano con `agregar_documentos` + 19 del manual)

> **Nota:** en la consola, el inventario mostraba el texto sin la letra "n" ("Ma ual", "co exió "). La causa es `src/rag_indexer.py:164`, donde `texto.replace("n", " ")` reemplaza la letra *n* en vez del salto de línea. Debería ser `texto.replace("\n", " ")`. En este documento, el contenido sale de `datos["documents"]`, que está bien.

## 1. Recuperación

**Pregunta:** ¿Cuántos reintentos tengo ante un error?
**Retriever:** `vs.as_retriever(search_kwargs={"k": 2})`

### Contexto formateado

```text
[1] - Primer reintento: espera de 2 segundos.
- Segundo reintento: espera de 4 segundos.
- Tercer reintento: espera de 8 segundos.

[2] sistema aplica una política de espera exponencial con un máximo de 3 intentos:
```

### Diccionario de citas

| Cita | Fuente |
|---|---|
| [1] | `manual_de_usuario.txt` |
| [2] | `manual_de_usuario.txt` |

Los dos chunks recuperados responden la pregunta: el máximo de 3 intentos está en [2] y los tiempos de espera en [1]. El chunk [2] empieza a mitad de frase ("sistema aplica…") porque es la parte que se repite (overlap) con el chunk anterior, el #4.

## 2. Inventario de chunks en Chroma

Todos los chunks del manual tienen la metadata `{'fuente': 'manual_de_usuario.txt', 'fecha': '2026-11-13'}`. Chroma no garantiza el orden de las claves, por eso en la consola aparecían en distinto orden.

| # | ID | Metadata | Contenido |
|---|---|---|---|
| 1 | `doc_nuevo_0` | **None** | Los envios nacionales tardan entre 5 y 10 dias habiles. |
| 2 | `467cafdd-3249-480f-9694-edd8cfd0ef2c` | manual | # Manual de Integración y Operación - API de Pagos y Notificaciones v2.4 |
| 3 | `9c46c34c-d65a-4594-8f57-4510d6d1bc89` | manual | ## 1. Política de Reintentos y Conexión de Red |
| 4 | `cd1c59eb-9bd8-4a0e-96db-eba6e975c1c4` | manual | El cliente HTTP reintenta las solicitudes de manera automática ante la presencia de un TimeoutError o fallos temporales de conexión (códigos de estado 502, 503 y 504). El sistema aplica una política |
| 5 | `3a590eaf-3c66-48f5-b1a3-10992aa0601b` | manual | sistema aplica una política de espera exponencial con un máximo de 3 intentos: |
| 6 | `a6e9d9ab-c552-4f22-923a-cae8a226d64f` | manual | - Primer reintento: espera de 2 segundos.<br>- Segundo reintento: espera de 4 segundos.<br>- Tercer reintento: espera de 8 segundos. |
| 7 | `bc680ad3-90a6-411e-ab93-b14be598feff` | manual | Si tras el tercer intento la conexión no se restablece, el cliente arroja una excepción NetworkConnectionError y registra el incidente en el log de auditoría. |
| 8 | `1610938d-a90e-4332-87d9-e512f5874b5e` | manual | ## 2. Errores de Autenticación y Autorización |
| 9 | `0784ca51-12e6-452a-8500-6133bdd7a036` | manual | Los errores asociados a credenciales inválidas (códigos HTTP 401 Unauthorized y 403 Forbidden) no activan ningún mecanismo de reintento automático. La ejecución finaliza de inmediato arrojando un |
| 10 | `195b85de-fb0d-4a78-ab55-1f15d47459a2` | manual | de inmediato arrojando un AuthenticationError. Para resolver este problema: |
| 11 | `69146c00-737a-457e-b80a-29fac8e2cb36` | manual | - Confirme que el parámetro API_KEY esté correctamente declarado en el entorno de ejecución.<br>- Verifique que el token de acceso no haya expirado (vigencia estándar de 24 horas). |
| 12 | `e12b6f75-fac4-4ec5-bbe1-b4a239772f34` | manual | - Revise que la cuenta emisora posea permisos de escritura sobre la colección solicitada. |
| 13 | `61856045-5da0-4c2c-ab50-0d321ab49e15` | manual | ## 3. Límites de Tasa (Rate Limiting) y Cuotas<br>El entorno estándar permite hasta un máximo de 60 peticiones por minuto por cada clave de API individual. Cuando se excede este volumen: |
| 14 | `014a8b3f-585b-4baa-a65d-39881dce1b30` | manual | - El servidor responderá con el código HTTP 429 Too Many Requests. |
| 15 | `63acb5a3-f02f-4732-8f82-751ed11af19d` | manual | - La cabecera 'Retry-After' indicará el número de segundos que el cliente debe suspender el envío de tráfico antes de retomar la operación. |
| 16 | `7aa7394b-6760-48ba-b1f9-a793edd0d1fc` | manual | - El cliente debe pausar su hilo de ejecución durante dicho intervalo para evitar el bloqueo temporal de la dirección IP. |
| 17 | `ffa62924-d353-45ae-b06c-0fd0526848f3` | manual | ## 4. Control de Costos y Facturación de Sesión<br>El consumo computacional de cada llamada se contabiliza en una variable de sesión en memoria durante la ejecución activa del proceso. |
| 18 | `d1f71011-64ae-441b-82a2-c2430f19cad8` | manual | - Las consultas de solo lectura consumen 1 unidad de crédito por cada bloque de 100 registros recuperados. |
| 19 | `5cf3ce75-75a7-40d4-a1d1-fbc98caaf4f1` | manual | - Las operaciones de escritura y actualización consumen 5 unidades de crédito por transacción confirmada. |
| 20 | `9a376ae4-122d-4fe3-b311-3ec2a1b5c6e3` | manual | Al cerrar la sesión del cliente mediante el método client.close(), se emite un reporte consolidado con el total de unidades consumidas y se sincroniza con el módulo de facturación central. |

## 3. Observaciones

- **IDs mezclados.** Solo `doc_nuevo_0` tiene un id explícito. Los 19 chunks del manual tienen UUID porque `indexar_corpus` no envía `ids` (está el `#Todo` de la línea 54). Para medir precisión y exhaustividad (Bloque 27), conviene que todos los chunks tengan ids estables.
- **Un chunk sin metadata.** `doc_nuevo_0` se agregó sin `metadatas`. Si se recupera, `formatear_contexto` lo cita como `"desconocida"`.
- **Chunks muy pequeños.** Los encabezados (#2, #3, #8) quedaron como chunks propios con `chunk_size=200`. Aportan poco contenido y pueden ocupar lugares del top-k.
- **Overlap visible.** Los pares #4/#5 y #9/#10 repiten el final del anterior al inicio del siguiente ("sistema aplica una política", "de inmediato arrojando un"). Así funciona `chunk_overlap=30`.
- **Texto sin tildes en `doc_nuevo_0`.** El texto guardado ("envios… dias habiles") no coincide con el del código ("envíos… días hábiles"): se indexó una versión anterior del texto.
