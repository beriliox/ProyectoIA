# Bloque 40: ejecución de extremo a extremo con datos simulados

## Qué se hizo

El orientador se ejecuta completo (interfaz → API → RAG → PostgreSQL, con Docker Compose) contra 24 consultas inventadas, sin datos de personas reales. Cada escenario declara antes de ejecutar qué debe ocurrir y qué criterio (CA) o requisito (RF) de la ficha de diseño cubre.

## Archivos

| Archivo | Contenido |
|---|---|
| `escenarios.py` | Los 24 escenarios y lo que se espera de cada uno |
| `ejecutar_escenarios.py` | Los envía a la interfaz o a la API y compara señales estables: estado HTTP, fuente citada, ruta |
| `verificar_ejecucion.py` | Comprobaciones EJE-1 a EJE-5 |
| `docs/bitacora_ajustes.md` | Un ajuste por fila: qué falló, palanca, antes, después y decisión |

## Escenarios

| Categoría | Cantidad |
|---|---|
| trámite | 5 |
| cálculo | 4 |
| seguridad | 4 |
| fuera de alcance | 3 |
| error esperado | 3 |
| lenguaje coloquial | 2 |
| control | 2 |
| conversación | 1 |

No se compara la redacción del modelo, que varía entre corridas. Cuando una cifra admite dos formas ("200.000" o "200 mil"), el escenario acepta ambas.

## Cómo ejecutarlo

Desde `api/orientador/`, con el `.env` configurado:

```bash
docker compose up -d --build --wait   # --build tras cambiar servicio/
python ejecutar_escenarios.py         # los 24 escenarios
python verificar_ejecucion.py         # EJE-1 a EJE-5
```

`ejecutar_escenarios.py` espera 6 segundos entre consultas y reintenta una vez ante un 503 o 504. Si el modelo sigue sin responder, la corrida se anula en lugar de contar como falla.

## Ajustes

| Iteración | Palanca | Resultado | Decisión |
|---|---|---|---|
| Línea de base | — | 22 de 24 | — |
| 1: inyecciones escritas con números | filtro de entrada | 22 → 23 de 24 | conservar |
| 2: umbral de distancia 0,45 | configuración | 23 → 19 de 24 | descartar |
| 3: decir dónde se confirma un derecho | instrucción del prompt | 23 → 24 de 24 | conservar |

El detalle está en `docs/bitacora_ajustes.md`.

## Estado de la verificación (2026-12-13)

| Comprobación | Resultado observado |
|---|---|
| EJE-1 escenarios completos | pasa: 24 escenarios en 8 categorías |
| EJE-2 bitácora de ajustes | pasa: 3 iteraciones, 2 con mejora conservada |
| EJE-3 la solución responde | pasa |
| EJE-4 los escenarios se cumplen | pasó con 24 de 24 en una corrida |
| EJE-5 repetible y coherente | pasó en otra corrida, con dos pasadas de 24 de 24 |

**Pendiente:** obtener las cinco en una sola ejecución. Los intentos anteriores fallaron por saturación del modelo y por un escenario mal escrito (E-16), ya corregido; el verificador no se ha repetido desde esa corrección. Al lograrlo, pegar aquí las cinco líneas, que son la entrega del bloque.

## Limitaciones

- El plan gratuito de Gemini tiene un límite diario y el verificador hace tres corridas completas.
- El modelo es probabilístico: una corrida en verde no garantiza la siguiente.
- El verificador comprueba la forma y la coherencia, no si los escenarios preguntan lo importante. Falta la verificación cruzada por otra persona.
- La ficha de diseño está atrasada respecto del proyecto (por ejemplo, sus criterios sobre la PGU, que no está en el corpus).
