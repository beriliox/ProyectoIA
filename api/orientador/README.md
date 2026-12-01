# Bloque 36: validación y pruebas del orientador

Servicio FastAPI del orientador de trámites y beneficios, con entradas validadas, un único formato de error y una tabla de casos que se ejecuta desde dentro (pytest) y desde fuera (HTTP).

Su lógica (`servicio/logica.py` de esta carpeta) consulta el RAG del Gate 2 (`src/servicio_rag.py`) y deja solo las fuentes que respaldan la respuesta.

## Ejecutar

Todo se ejecuta desde la raíz del repositorio, con el entorno activado y `pip install -r requirements.txt`. Las consultas reales necesitan la clave en `.env` y el índice (`python src/servicio_rag.py indexar`).

```bash
python -m pytest -q api/orientador/tests          # desde dentro, sin clave ni cuota
uvicorn api.orientador.servicio.main:app --reload # terminal A
python -m api.orientador.cliente_externo          # terminal B, por HTTP
python -m api.orientador.registrar_pruebas        # terminal B, guarda la evidencia
```

Los dos últimos aceptan otra dirección como argumento; por omisión usan `http://127.0.0.1:8000`.

## Endpoints

| Petición | Comportamiento |
|---|---|
| `GET /salud` | `200` con `{"estado":"ok"}` |
| `POST /consultas` | Pregunta de 3 a 500 caracteres tras recortar espacios. Devuelve `respuesta`, `fuentes` y `trace_id` |
| `GET /secciones/{codigo}` | La sección publicada que respalda una respuesta. `ABC` da `422` (formato) y `sec_99` da `404` (no existe) |
| `GET /consultas` | `405`: la ruta recibe `POST` |

Los errores traen `codigo` y `mensaje`; el `422` agrega `campos`, sin repetir el valor enviado. El `500` es genérico.

## Archivos

| Archivo | Contenido |
|---|---|
| `servicio/` | `main` (rutas), `esquemas` (contrato), `errores` (formato común), `logica` |
| `casos.py` | Cada petición, su estado esperado y un fragmento que debe aparecer |
| `tests/test_api.py` | La tabla con `TestClient` y el modelo simulado, más el caso del 500 |
| `cliente_externo.py` | La misma tabla por HTTP |
| `registrar_pruebas.py` | Exige 3 válidos, 5 inválidos y los estados 404, 405 y 422; guarda `docs/registro_pruebas.md` |

## Límites

- En pytest el modelo está simulado: prueba el contrato HTTP, no la calidad de las respuestas. La evidencia con el modelo real es la ejecución por HTTP.
- Los casos V-01 a V-03 dependen de la redacción del modelo y pueden variar entre ejecuciones.
