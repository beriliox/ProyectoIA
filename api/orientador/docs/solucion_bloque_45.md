# Bloque 45: documentación de endpoints y prueba de transferencia

## En simple

Tres cosas: una referencia de la API con ejemplos que el propio servicio responde, una prueba con otra persona para ver
si entiende la documentación, y el registro de las decisiones y limitaciones del proyecto.

## Archivos

| Archivo | Qué hace |
|---|---|
| `ejemplos_api.py`, `generar_api_md.py`, `docs/api.md` | Referencia generada; `--comprobar` avisa si quedó vieja |
| `transferencia.py`, `registrar_transferencia.py`, `verificar_transferencia.py` | Registro y verificación de la prueba con otra persona |
| `docs/decisiones.md`, `docs/limitaciones.md`, `verificar_decisiones.py` | Decisiones, limitaciones y su cruce con la matriz de riesgos |

## Cómo ejecutarlo

Desde `api/orientador/`, sin clave ni cuota:

```bash
python generar_api_md.py --comprobar
python verificar_decisiones.py
python verificar_transferencia.py   # falla hasta que alguien haga la prueba
```

## La prueba con otra persona (pendiente)

1. Busca a alguien que no conozca el proyecto. Necesita Git, Docker, Python 3.14 y una clave de Gemini.
2. Dale solo la dirección del repositorio. Usa únicamente `README.md` y `docs/api.md`.
3. No hables ni señales la pantalla. Si pasa dos minutos sin avanzar, puede preguntar, y esa pregunta se cuenta.
4. Toma el tiempo. Sus tareas, en orden: poner el servicio en marcha; consultar en qué tramo de Fonasa está alguien que
   gana 600 mil; crear un historial y verlo; provocar un error y explicar qué recibió; hacer dos preguntas propias.
5. Anota lo que pasó en `transferencia.py` y ejecuta `python registrar_transferencia.py --escribir`.
6. Corrige lo que sea de la documentación (la referencia se corrige en el generador, no en `docs/api.md`). Lo que sea
   del producto se declara en `docs/limitaciones.md`.
7. Si no cumplió la meta (30 minutos y 0 preguntas), repite con otra persona y agrega la segunda pasada.

## Adaptaciones respecto de la guía

- Los ejemplos de `/consultas` usan un modelo de mentira, para que el documento no cambie en cada ejecución.
- Al escribir la referencia se vio que `/consultas` podía responder 503 y 504 sin declararlo; ahora los declara.

## Entrega

La ruta del repositorio y la salida de `verificar_decisiones.py`, `verificar_riesgos.py`, `verificar_readme.py` y
`verificar_transferencia.py`.
