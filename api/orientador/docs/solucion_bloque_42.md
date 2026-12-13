# Bloque 42: matriz de pruebas

## En simple

Una tabla de casos **válidos, inválidos y de borde**. Lo esperado se escribe antes de ejecutar, a partir de la ficha o del contrato, y se comprueba que la tabla es capaz de detectar un error.

## Archivos

| Archivo | Qué hace |
|---|---|
| `matriz_pruebas.py` | Los 8 escenarios y qué requisito cubre cada uno |
| `ejecutar_matriz.py` | Los ejecuta contra la solución levantada y escribe el registro |
| `docs/matriz_pruebas.md` | Registro de la última ejecución |
| `verificar_matriz.py` | Revisa la matriz y el registro (MAT-1 a MAT-6) |
| `tests/test_matriz.py` | Pruebas del ejecutor, sin red |

## ¿La matriz puede fallar?

Se introdujeron a propósito dos defectos temporales en `servicio/esquemas.py`, ejecutando en memoria los escenarios que no llaman al modelo. Después se restauró el archivo.

| Defecto | Resultado |
|---|---|
| El límite de la pregunta sube de 500 a 501 | Lo detecta MP-05 |
| Se quita el recorte de espacios | Con 7 escenarios **no se detectaba**. Se agregó MP-08 (solo espacios), que sí lo detecta |

## Pendiente para la interfaz final

La interfaz actual es temporal. MP-03 comprueba RF-07 (hay una página donde escribir y enviar la pregunta), pero no CA-05, que pide el botón "Consultar" (hoy dice "Preguntar"). La interfaz final, prevista tras el Bloque 45, debe cumplirlo y sumarlo a la matriz.

## Cómo ejecutarlo

Desde `api/orientador/`, con `docker compose up -d --wait`:

```bash
python ejecutar_matriz.py --escribir
python verificar_matriz.py
```

MP-01 y MP-02 llaman al modelo y gastan cuota de Gemini. Si cambia un escenario hay que volver a generar el registro, o MAT-4 falla.

## Entrega

La ruta del repositorio y las seis líneas de `python verificar_matriz.py`.

## Adaptaciones respecto de la guía

- El ejecutor usa la solución levantada, porque las preguntas válidas necesitan el índice, el modelo y la base de datos.
- Las pruebas quedan en `tests/test_matriz.py` y la ficha se lee desde `../../docs/`.
- No se creó `mirar.py`: es una ayuda para depurar y `curl` cumple lo mismo.
