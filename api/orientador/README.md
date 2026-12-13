# Orientador de trámites y beneficios

Responde preguntas sobre Fonasa, el Registro Social de Hogares, bonos para familias y vivienda en Chile, citando la sección de las fuentes que respalda cada respuesta. Solo orienta: no realiza trámites ni confirma derechos. Usa Gemini y un índice de los textos de `corpus/`.

Operaciones (documentación interactiva en `/docs`):

- `GET /salud`: dice si el servicio está arriba.
- `POST /consultas`: recibe `{"pregunta": "..."}` (3 a 500 caracteres) y devuelve `respuesta`, `fuentes`, `ruta` y `trace_id`.
- `POST /historiales`, `GET /historial`, `DELETE /historial`: historial con alias, consentimiento y un código.
- `GET /secciones/{codigo}`: una sección publicada, como `sec_12`.
- `GET /fuentes/{archivo}/{numero}`: la sección del corpus que cita una respuesta.

Cada operación, con ejemplos y errores, está en `docs/api.md`.

## Requisitos

- Git.
- Docker con Compose: comprueba con `docker compose version`.
- Los puertos 8001, 8081 y 5433 libres (y el 8000 si arrancas sin Docker).
- Para las pruebas o arrancar sin Docker: Python 3.14, la misma versión de la imagen.
- Una clave de la API de Gemini. Las pruebas no la necesitan.

## Instalación para desarrollo

Desde la raíz del repositorio:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r api/orientador/requirements-dev.txt
```

En Windows, la activación es `.venv\Scripts\activate`. Termina sin errores.

## Configuración

Desde `api/orientador/`, copia la plantilla y completa los dos secretos. El archivo `.env` no se sube a git.

```bash
cp .env.example .env
```

| Variable | Qué es | Por omisión |
|---|---|---|
| `API_KEY` | (secreto) Clave de Gemini. Sin ella las consultas fallan | vacía |
| `POSTGRES_PASSWORD` | (secreto) Contraseña de la base. Sin ella Compose no arranca | vacía |
| `POSTGRES_USER` | (configuración) Usuario de la base | `orientador` |
| `POSTGRES_DB` | (configuración) Nombre de la base | `orientador` |
| `POSTGRES_HOST` | (configuración) Servidor de la base; Compose pone `db` | `127.0.0.1` |
| `POSTGRES_PORT` | (configuración) Puerto de la base | `5433` |
| `DATABASE_URL` | (secreto) Conexión completa; si se define, reemplaza a las `POSTGRES_` | sin definir |
| `API_URL` | (configuración) Dirección de la API para la interfaz | `http://api:8000` en Compose |
| `RAG_ORIGEN` | (configuración) `orientador` o `gate2` | `orientador` |
| `UMBRAL_DISTANCIA` | (configuración) Distancia máxima de un fragmento para llegar al modelo | `0.65` |
| `TIMEOUT_MODELO` | (configuración) Segundos por intento de cada llamada a Gemini | `12` |
| `INTENTOS_MODELO` | (configuración) Intentos ante 429, 5xx o timeout | `2` |
| `TRAZAS_ARCHIVO` | (configuración) Archivo de las trazas | `logs/trazas.jsonl` |
| `TRAZAS_CONTENIDO` | (configuración) `1` guarda también el texto en las trazas; solo desarrollo | apagado |
| `ESPERA_CUOTA` | (configuración) Segundos que espera la evaluación ante un 429 | `30` |

## Cómo arrancar

**Con Docker (solución completa).** Desde `api/orientador/`, la primera vez se crean las tablas y el índice (gasta embeddings de Gemini). Antes hace falta `indice_gate2/` en la raíz: si no existe, ver Problemas frecuentes.

```bash
docker compose run --rm api alembic -c api/orientador/alembic.ini upgrade head
docker compose run --rm api python -m api.orientador.servicio.documentos indexar api/orientador/corpus
docker compose up -d --build --wait
```

API en http://127.0.0.1:8001/docs e interfaz en http://127.0.0.1:8081.

**Sin Docker (solo la API).** Desde la raíz del repositorio, con el entorno activado:

```bash
uvicorn api.orientador.servicio.main:app --port 8000
```

Queda en http://127.0.0.1:8000/docs.

**Desarrollar la interfaz (React), todo dentro de Docker.** No necesitas Node en tu equipo. Desde `api/orientador/`:

```bash
docker compose up -d interfaz-dev                # la primera vez instala las dependencias; tarda
docker compose logs -f interfaz-dev              # espera a que aparezca "ready"
```

Abre http://127.0.0.1:5173 y edita los archivos de `interfaz/web/src/`: la página se actualiza al guardar.

```bash
docker compose exec interfaz-dev npm test              # pruebas de React
docker compose exec interfaz-dev npm run lint
docker compose exec interfaz-dev npm install paquete   # agregar una dependencia
docker compose stop interfaz-dev                       # detener el servidor de desarrollo
docker compose --profile dev down             # detener todo, incluido el de desarrollo
```

Para ver los cambios en la versión final (http://127.0.0.1:8081): `docker compose up -d --build interfaz`.

## Cómo comprobar que funciona

1. `docker compose ps` muestra `db`, `api` e `interfaz` en `healthy`.
2. `curl -s http://127.0.0.1:8001/salud` responde `{"estado":"ok"}`.
3. En http://127.0.0.1:8081 consulta "Gano 600 mil pesos, ¿en qué tramo de Fonasa estoy?": debe responder tramo C y citar `corpus/fonasa.txt`.
4. Sin Docker ni clave: `curl -s http://127.0.0.1:8000/secciones/sec_12` devuelve la sección sobre la Pensión Garantizada Universal.

Para detener, desde `api/orientador/`: `docker compose down` (con `-v` borra además la base y el índice).

## Pruebas

Desde la raíz, con el entorno activado. No usan clave ni cuota:

```bash
python -m pytest -q api/orientador/tests
```

Comprobaciones de cada entrega, desde `api/orientador/`:

| Comando | Qué comprueba | ¿Gasta cuota? |
|---|---|---|
| `python verificar_ejecucion.py` | Escenarios de extremo a extremo | sí |
| `python verificar_registro.py` | Registro de la ejecución | no |
| `python verificar_matriz.py` | Casos válidos, inválidos y de borde | sí |
| `python verificar_riesgos.py` | Riesgos y mitigaciones | no |
| `python verificar_readme.py` | Que este README sea completo y no mienta | no |
| `python generar_api_md.py --comprobar` | Que `docs/api.md` esté al día | no |
| `python verificar_decisiones.py` | Decisiones y limitaciones coherentes | no |
| `python verificar_transferencia.py` | Prueba con otra persona | no |
| `python probar_en_frio.py` | Que las instrucciones funcionen en una copia limpia | no |

## Decisiones técnicas

El detalle de cada una, con lo que se descartó, está en `docs/decisiones.md`.

- **Recuperación por significado con un umbral (D-01).** Las personas no usan las palabras del texto. Cuesta una llamada de embeddings por consulta, y el umbral se calibró con pocas preguntas.
- **Cálculos en Python, no en el modelo (D-02).** El modelo erraba tramos de Fonasa. Cuesta mantener los topes copiados del corpus (una prueba avisa si cambian).
- **Reglas antes y después del modelo (D-03).** Se bloquean órdenes sospechosas y cifras o documentos sin respaldo. Son repetibles, pero no entienden paráfrasis.
- **Historial con alias y código, sin RUT ni contraseña (D-04).** Se guarda lo mínimo; quien pierde el código pierde su historial.
- **Plan gratuito de Gemini (D-05).** No cuesta dinero, pero permite 500 solicitudes diarias y a veces responde saturado.
- **Tres contenedores (D-06).** La interfaz solo habla con la API y no tiene la clave. Hay más piezas que arrancar.
- **Referencia de la API generada (D-07).** `docs/api.md` sale de ejecutar ejemplos; cada operación nueva exige uno.

## Limitaciones conocidas

Cada una está en `docs/limitaciones.md`, con su origen, su efecto y lo que se decidió.

- **LIM-01. No detecta una orden con las letras separadas** ("i-g-n-o-r-a").
- **LIM-02. No detecta una afirmación sin cifras agregada** a una respuesta correcta.
- **LIM-03. No detecta una cifra escrita con letras.**
- **LIM-04. No responde si se agota la cuota diaria del modelo.**
- Las respuestas varían entre ejecuciones porque el modelo es probabilístico.

## Estructura del repositorio

Rutas relativas a `api/orientador/`:

| Ruta | Contenido |
|---|---|
| `servicio/` | La API: rutas, contrato, cadena de respuesta, historial y trazas |
| `interfaz/` | La página web (React, en `interfaz/web/`), el reenvío a la API y su contenedor |
| `corpus/` | Los textos que se consultan |
| `migraciones/` | Versiones de la base de datos |
| `tests/` | Pruebas sin clave ni cuota |
| `docs/` | Registros de cada bloque y `docs/guia_tecnica.md` con el detalle |
| `compose.yml` y `Dockerfile` | Cómo se construye y se levanta |
| `../../src/` | RAG del Gate 2, que la imagen también usa |

## Problemas frecuentes

- **Falta `indice_gate2/` al construir.** No está en git. Desde la raíz, con la clave en `.env`: `python src/servicio_rag.py indexar`.
- **`required variable POSTGRES_PASSWORD is missing a value`.** Complétala en `.env`.
- **Puerto ocupado.** Cierra el otro programa o cambia el número de la izquierda en `ports` de `compose.yml`.
- **`503 modelo_saturado`.** Gemini está saturado o se agotó la cuota diaria. Espera y repite; la cuota diaria se renueva de madrugada.
- **Todo responde "No tengo contexto confiable".** Falta indexar el corpus (ver Cómo arrancar).
- **Docker deja de responder.** Revisa el espacio libre en disco.
