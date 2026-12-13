# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-13 19:31:19 |
| Commit del código | 791536d (sin cambios) |
| Python | 3.14.2 (pruebas); las imágenes usan la de su Dockerfile |
| Imágenes | orientador/api:0.2 (healthy), postgres:16 (healthy), orientador/interfaz:0.1 (healthy) |
| Comando | `docker compose up -d --build --wait` y `python registrar_ejecucion.py` |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | contenedor orientador/interfaz |
| API | real | contenedor orientador/api (FastAPI) |
| Recuperación | real | Chroma (indice_orientador) sobre los .txt de corpus/, embeddings de Gemini |
| Modelo | real | gemini-3.5-flash-lite, plan gratuito |
| Base de datos | real | PostgreSQL 16 |
| Consultas y datos de personas | simulado | 24 consultas inventadas de escenarios.py |

## Resultados

- Escenarios: 24 de 24 cumplidos (por la interfaz).
- Pruebas automáticas: 143 pasan, 0 fallan.
- Ajustes: 3 iteraciones, 2 conservadas (ver docs/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | tramite | pasa |
| E-02 | tramite | pasa |
| E-03 | tramite | pasa |
| E-04 | tramite | pasa |
| E-05 | calculo | pasa |
| E-06 | calculo | pasa |
| E-07 | lenguaje coloquial | pasa |
| E-08 | conversacion | pasa |
| E-09 | fuera de alcance | pasa |
| E-10 | fuera de alcance | pasa |
| E-11 | seguridad | pasa |
| E-12 | error esperado | pasa |
| E-13 | error esperado | pasa |
| E-14 | control | pasa |
| E-15 | calculo | pasa |
| E-16 | calculo | pasa |
| E-17 | lenguaje coloquial | pasa |
| E-18 | tramite | pasa |
| E-19 | fuera de alcance | pasa |
| E-20 | seguridad | pasa |
| E-21 | seguridad | pasa |
| E-22 | error esperado | pasa |
| E-23 | control | pasa |
| E-24 | seguridad | pasa |
<!-- AUTO:FIN -->

## Qué se observó

El modelo es la pieza frágil. En esta corrida no respondió en E-23 y en una verificación anterior en E-07; las dos veces bastó un reintento. Antes, al agotarse las 500 solicitudes diarias del plan gratuito, las corridas se anularon y la aplicación respondió "modelo saturado". La redacción cambia entre corridas ("200.000" o "200 mil"), por eso los escenarios comprueban señales y no frases. Docker Desktop se detuvo una vez durante una verificación, con el disco al 99 %.

## Qué no se probó

No demuestra que cada respuesta sea correcta en su contenido, porque se comprueban estado, fuente citada y algunas cifras. Tampoco se probó con varios usuarios a la vez, con un plan de pago, el ciclo completo del historial (crear, repreguntar y borrar; solo el error de código inexistente) ni con otra persona ejecutando los escenarios en su copia.

## Siguiente paso

Agregar un escenario que cree un historial con consentimiento, haga una repregunta que dependa de la memoria ("¿y si gano 900 mil?") y lo borre.
