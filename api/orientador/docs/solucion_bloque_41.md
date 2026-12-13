# Bloque 41: registro de la evidencia de ejecución

## En simple

El Bloque 40 demostró que la aplicación funciona. Este bloque lo deja **por escrito**, para que otra persona sepa con qué código se probó, qué piezas eran reales, qué resultado dio y qué quedó sin probar.

## Archivos

| Archivo | Qué hace |
|---|---|
| `registrar_ejecucion.py` | Ejecuta los escenarios y escribe `docs/registro_ejecucion.md` |
| `verificar_registro.py` | Revisa ese registro (REG-1 a REG-6) sin llamar al modelo |
| `buscar_secretos.py` | Impide que una clave o contraseña quede escrita en el registro |
| `tests/test_registro.py` | Pruebas de lo anterior, sin Docker ni modelo |

## Pasos

Desde `api/orientador/`:

1. Confirmar el código en git.
2. `docker compose up -d --build --wait`
3. `python verificar_ejecucion.py` → debe dar 5 de 5.
4. `python registrar_ejecucion.py`
5. Abrir `docs/registro_ejecucion.md` y escribir, debajo de `AUTO:FIN`: **Qué se observó**, **Qué no se probó** y **Siguiente paso**.
6. `python verificar_registro.py` → debe dar 6 de 6.
7. Confirmar el registro en un segundo commit.

El orden importa: el registro anota el commit del código. Si el código cambia después, REG-3 falla y hay que generarlo de nuevo. Lo escrito entre `AUTO:INICIO` y `AUTO:FIN` no se edita a mano.

## Qué revisa el verificador

| Comprobación | Pregunta |
|---|---|
| REG-1 | ¿El registro tiene las dos zonas? |
| REG-2 | ¿Las tres secciones manuales están escritas? |
| REG-3 | ¿El código sigue siendo el que se probó? |
| REG-4 | ¿Las cifras coinciden con la tabla de resultados? |
| REG-5 | Si hubo un componente de respaldo, ¿se declara? |
| REG-6 | ¿No hay claves ni contraseñas? |

## Decisiones

- No hay componente de respaldo: el modelo real está integrado, así que no se crea `docs/respaldos.md`.
- "El código" incluye `src/` y `corpus_tramites.txt`, porque el `Dockerfile` los copia.
- El control de secretos reconoce los dos formatos de clave de Google.

## Entrega

La ruta del repositorio y las líneas de resultado de `verificar_ejecucion.py` y `verificar_registro.py`.

## Estado (2026-12-13)

Los scripts están hechos, sus pruebas pasan y `verificar_ejecucion.py` dio 5 de 5. **Falta** el commit del código, generar `docs/registro_ejecucion.md`, escribir sus tres secciones y obtener 6 de 6.
