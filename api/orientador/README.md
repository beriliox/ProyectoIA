# Orientador: servicio FastAPI, pruebas y contenedor

Servicio FastAPI del orientador de trámites y beneficios, con entradas validadas, un único formato de error y una tabla de casos que se ejecuta desde dentro (pytest) y desde fuera (HTTP). Se puede ejecutar en local o empaquetado en un contenedor de Docker.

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

## Ejecutar en un contenedor (Bloque 37)

Requisitos: Docker con el motor en ejecución (`docker ps` sin errores), la clave `API_KEY` en el `.env` de la raíz y el índice creado en `indice_gate2/` (se copia a la imagen). Si falta el índice, créalo antes de construir:

```bash
python src/servicio_rag.py indexar
```

Todo se ejecuta desde la raíz del repositorio, porque la imagen necesita `src/`, el corpus y el índice.

```bash
# 1. Comprobar el Dockerfile sin construirlo: 7 de 7 reglas
python api/orientador/verificar_dockerfile.py

# 2. Construir la imagen
docker build -f api/orientador/Dockerfile -t orientador:0.1 .

# 3. Levantar el contenedor (la clave entra al arrancar, no queda en la imagen)
docker run -d --name orientador -p 8000:8000 --env-file .env orientador:0.1

# 4. Esperar a "healthy" y probar
docker ps
curl -s http://127.0.0.1:8000/salud
curl -s -X POST http://127.0.0.1:8000/consultas -H "Content-Type: application/json" \
  -d '{"pregunta": "¿Qué edad y residencia exige la PGU?"}'

# 5. Verificar la imagen: 6 de 6 comprobaciones (usa el puerto 8099 y la API_KEY del entorno o del .env)
python api/orientador/verificar_imagen.py orientador:0.1
```

La documentación interactiva queda en `http://127.0.0.1:8000/docs`. Para ejecutar los casos contra el contenedor: `python -m api.orientador.cliente_externo`.

Operación:

```bash
docker logs orientador         # registro del servicio
docker stop orientador && docker rm orientador
```

Si el puerto 8000 está ocupado (por ejemplo, por `uvicorn` local), detén ese proceso o publica otro puerto con `-p 8001:8000`. Si el nombre `orientador` ya existe, elimínalo con `docker rm -f orientador`.

Qué contiene la imagen: `servicio/` de esta carpeta, `src/servicio_rag.py`, `corpus_tramites.txt` e `indice_gate2/`, sobre `python:3.14-slim` y con un usuario sin privilegios. No lleva `.env`, `.git`, el entorno virtual ni las pruebas. Si cambias el corpus, vuelve a indexar y a construir la imagen.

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
| `Dockerfile` y `Dockerfile.dockerignore` | Receta de la imagen y lo que no debe entrar en ella (se construye desde la raíz) |
| `requirements.txt` y `requirements-dev.txt` | Dependencias de ejecución (las de la imagen) y de prueba, con versión fija |
| `verificar_dockerfile.py` | Comprueba 7 reglas del Dockerfile sin construir la imagen |
| `verificar_imagen.py` | Arranca la imagen, comprueba salud, usuario, contenido y la tabla de casos, y elimina el contenedor |

## Límites

- La imagen incluye el índice de tu equipo (`indice_gate2/` está en `.gitignore`): quien clone el repositorio debe crearlo antes de construir.
- `verificar_imagen.py` hace consultas reales, así que gasta cuota del modelo en cada ejecución.
- En pytest el modelo está simulado: prueba el contrato HTTP, no la calidad de las respuestas. La evidencia con el modelo real es la ejecución por HTTP.
- Los casos V-01 a V-03 dependen de la redacción del modelo y pueden variar entre ejecuciones.
