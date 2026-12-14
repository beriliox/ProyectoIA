# Guía técnica del orientador (detalle por bloque)

Referencia ampliada. Para instalar y ejecutar, parte por `../README.md`. Las rutas de este documento son relativas a `api/orientador/` o a la raíz del repositorio, según se indica en cada sección.

Servicio FastAPI del orientador de trámites y beneficios, con entradas validadas, un único formato de error y una tabla de casos que se ejecuta desde dentro (pytest) y desde fuera (HTTP). Se puede ejecutar en local, empaquetado en un contenedor de Docker o junto con una interfaz web mediante Docker Compose.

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

## Ejecutar con Docker Compose (Bloque 38)

Levanta con un comando tres servicios: la **API** del orientador, una **interfaz** web mínima que la consulta y una base de datos **Postgres** (`db`). Todos los comandos de esta sección se ejecutan desde `api/orientador/` (a diferencia de la sección anterior, que parte de la raíz). Compose construye la imagen de la API con el mismo `Dockerfile` del Bloque 37 y la interfaz con `interfaz/Dockerfile`; la API queda en el puerto 8001 y la interfaz en el 8081, así no chocan con el contenedor `orientador` de la sección anterior (8000). Hay dos redes privadas: `frontal` (interfaz y API) y `datos` (API y base de datos), de modo que la interfaz no llega a Postgres.

Requisitos:

- Docker con Compose (`docker compose version`).
- Los puertos **8001**, **8081** y **5433** libres en tu equipo (la base de datos se publica solo en `127.0.0.1:5433`; el 5432 se evita porque un Postgres local suele usarlo).
- La carpeta `indice_gate2/` en la raíz del repositorio. Está en `.gitignore`: en un clon nuevo se genera antes con `python src/servicio_rag.py indexar` (necesita la clave).
- Una clave de la API de Gemini.

La interfaz (`interfaz/main.py`) sirve una página con la consulta y el panel **Mi historial** (crear un alias con consentimiento, usar un código existente, ver y borrar las consultas). Reenvía todo a la API por la red interna de Compose, con un plazo de 60 s porque el modelo puede tardar; los errores de la API (por ejemplo el 422) los devuelve sin cambios, y si la API no responde contesta `502 api_no_disponible`. El código del historial viaja en la cabecera `X-Codigo-Historial` (nunca en la dirección), se guarda solo en el `sessionStorage` de la pestaña y se muestra una única vez al crearlo.

Configuración:

1. Copia la plantilla: `cp .env.example .env`
2. Completa `API_KEY` y `POSTGRES_PASSWORD` en `.env` (`POSTGRES_USER` y `POSTGRES_DB` valen `orientador` por omisión). Sin `POSTGRES_PASSWORD`, Compose se niega a arrancar. Es un **secreto**: el archivo `.env` no se sube a git y la clave nunca entra en las imágenes, solo en el contenedor al arrancar.

| Variable | Servicio | Tipo | Dónde se define |
|---|---|---|---|
| `API_KEY` | api | Secreto | `.env` |
| `API_URL` | interfaz | Configuración | `compose.yml` (`http://api:8000`) |
| `RAG_ORIGEN` | api | Configuración | `compose.yml` (por omisión `orientador`: responde con `indice_orientador`; `gate2` usa el índice del Gate 2) |
| `POSTGRES_PASSWORD` | db y api | Secreto | `.env` |
| `POSTGRES_USER`, `POSTGRES_DB` | db y api | Configuración | `.env` (por omisión `orientador`) |
| `POSTGRES_HOST`, `POSTGRES_PORT` | api | Configuración | `compose.yml` (`db` y `5432`); desde tu equipo el valor por omisión es `127.0.0.1:5433` |

Con `API_KEY` vacía los servicios arrancan, pero las consultas fallan con error 500. Compose lee por sí solo el `.env` de esta carpeta (`api/orientador/.env`). Si usas el `.env` de la raíz del repositorio con `--env-file ../../.env`, debe traer también `POSTGRES_PASSWORD`.

Arrancar (la primera construcción tarda varios minutos). **La primera vez** hay además dos pasos: crear las tablas e indexar el corpus dentro del contenedor (el índice vive en el volumen `indice_orientador`; indexar gasta embeddings de Gemini):

```bash
docker compose run --rm api alembic -c api/orientador/alembic.ini upgrade head
docker compose run --rm api python -m api.orientador.servicio.documentos indexar api/orientador/corpus
```

Sin indexar, la API responde "No tengo contexto confiable" a todo. Después, para arrancar:

```bash
docker compose up -d --build --wait
```

Cuando termine, la solución queda en estas direcciones:

- API y su documentación: http://127.0.0.1:8001/docs
- Interfaz web: http://127.0.0.1:8081

Comprobar que funciona:

1. `docker compose ps` debe mostrar `db`, `api` e `interfaz` en `healthy` (ejemplo en `docs/docker-compose-orientador.png`).
2. `curl -s http://127.0.0.1:8001/salud` responde `{"estado":"ok"}`.
3. `curl -s http://127.0.0.1:8081/salud` responde `{"estado":"ok","api":"http://api:8000"}`.
4. En http://127.0.0.1:8081 escribe "Gano 600 mil pesos, ¿en qué tramo de Fonasa estoy?" y pulsa Preguntar: debe responder Tramo C con la fuente `[1] fonasa.txt, sección N. Tramos de Fonasa` (el índice por omisión es el corpus de `corpus/`). Con `RAG_ORIGEN=gate2`, la pregunta de ejemplo es "¿Qué edad y residencia exige la PGU?".
5. Una pregunta de menos de 3 caracteres, como `a`, devuelve el error `entrada_invalida`: la interfaz transmite el 422 de la API sin cambios.

Datos que persisten: los volúmenes `postgres_data` (Postgres), `indice_orientador` (índice vectorial del corpus) y `trazas` (trazas de las consultas) sobreviven a `docker compose down`; solo se borran con `docker compose down -v`.

Detener (elimina contenedores y redes, y deja las imágenes y los volúmenes):

```bash
docker compose down
```

Problemas frecuentes:

- **`Bind for 0.0.0.0:8001 failed: port is already allocated`.** Otro programa usa el puerto. Detenlo o cambia el número de la izquierda en `ports` de `compose.yml` (y las direcciones de este README).
- **La consulta responde 500 `error_interno`.** Falta `API_KEY` o es inválida. Completa `.env` y recrea los contenedores con `docker compose up -d`: las variables se fijan al crear el contenedor.
- **`required variable POSTGRES_PASSWORD is missing a value`.** Falta la contraseña en `.env`. Complétala; si usas `--env-file`, el archivo indicado debe tenerla.
- **`Bind for 127.0.0.1:5433 failed`.** Otro programa usa el 5433: cambia el número de la izquierda del puerto de `db` en `compose.yml`.
- **La interfaz responde 502 `api_no_disponible`.** La API no está disponible: revisa `docker compose logs api`.
- **`COPY indice_gate2/ ... not found` al construir.** Falta el índice en la raíz del repositorio; genéralo como se indica en los requisitos.
- **La interfaz responde 404 a toda pregunta.** `API_URL` apunta a `localhost`; dentro de Compose debe ser `http://api:8000`, el nombre del servicio.

## Corpus

Cuatro temas en `corpus/` (52 secciones): Registro Social de Hogares (`rsh.txt`), Fonasa (`fonasa.txt`), bonos para familias e infancia (`bonos_familia_infancia.txt`) y vivienda y subsidios habitacionales (`vivienda.txt`). Se generaron con NotebookLM a partir de fuentes oficiales. Cada sección `## ` es un beneficio o trámite, se indexa como un solo fragmento y se cita con el archivo, el número y el título de la sección. Solo se indexan los archivos que están directamente en la carpeta, no los de subcarpetas.

Para recargarlo después de cambiar un archivo:

```bash
python -m api.orientador.servicio.documentos indexar api/orientador/corpus
```

## Módulo de documentos: indexar el corpus y consultar con RAG

Lee el corpus `.txt` de `corpus/` (un fragmento por sección `## `), calcula sus embeddings con Gemini (`gemini-embedding-001`), los guarda en una base vectorial (Chroma, en `indice_orientador/`) y responde preguntas con ese contenido, citando el archivo y la sección. Es independiente del RAG del Gate 2: usa su propio índice (`indice_orientador/`, no `indice_gate2/`), su propio prompt y sus propias trazas. **La API (`POST /consultas`) responde con este módulo por omisión** (`RAG_ORIGEN=orientador`); también se puede usar por línea de comandos, como se explica abajo. Cada consulta devuelve su `trace_id`, que se guarda junto a la consulta en el historial y permite buscarla en las trazas.

Tubería: `leer_txt` (una sección `## ` por chunk, con su fuente `archivo, sección N. Título`) → embeddings → Chroma → `recuperar` (los 5 chunks más cercanos) → `rag_orientador.responder` (filtro de inyección, datos personales ocultos, respuesta con citas `[n]`) → traza de cada etapa.

Requisitos: el entorno activado con `pip install -r requirements.txt` y `API_KEY` en `api/orientador/.env` o en el `.env` de la raíz. Todos los comandos se ejecutan **desde la raíz del repositorio**:

```bash
source venv/bin/activate
```

**1. Pruebas sin costo** (embeddings y modelo falsos: no usan la clave)

```bash
python -m pytest -q api/orientador/tests/test_documentos.py api/orientador/tests/test_trazas.py api/orientador/tests/test_rag_orientador.py
```

**2. Ver cómo se lee el corpus** (sin costo)

```bash
python -m api.orientador.servicio.documentos                                         # usa corpus/rsh.txt
python -m api.orientador.servicio.documentos chunks api/orientador/corpus/fonasa.txt  # otro archivo
```

Para `rsh.txt` informa 12 chunks y los imprime con su fuente y su número.

**3. Indexar** (gasta embeddings: unos pocos centavos por documento corto)

```bash
python -m api.orientador.servicio.documentos indexar api/orientador/corpus
```

Indexa todos los `.txt` de la carpeta (sin subcarpetas: `corpus/tmp/` no entra); para uno solo, pasa su ruta. Cada chunk queda en la colección `corpus_orientador` de `indice_orientador/`, con un id estable (`fonasa.txt:p1:c1`: archivo, número de sección, chunk) y su fuente (`fonasa.txt, sección 1. Tramos de Fonasa`).

**4. Reindexar** cuando cambies un `.txt`: vuelve a ejecutar el comando anterior. Reemplaza los chunks de ese documento y no duplica. Si indexas una carpeta, además borra del índice los documentos de esa carpeta que quitaste o renombraste (solo de esa carpeta: indexar otra carpeta no borra `corpus/`), después de indexar todo lo demás. Una carpeta sin `.txt` da error y no borra nada. Para empezar desde cero, borra el índice (está en `.gitignore` y se regenera):

```bash
rm -rf api/orientador/indice_orientador
```

**5. Comprobar qué hay guardado** (sin costo de generación)

```bash
python -c "from api.orientador.servicio import documentos as p; print(sorted(p.abrir_indice().get()['ids']))"
```

**6. Ver qué recupera una pregunta, sin el modelo** (un embedding por consulta)

```bash
python -m api.orientador.servicio.documentos consultar "¿Cuánto entrega el subsidio de arriendo?"
```

Imprime los 5 chunks más cercanos con su distancia (menor = más parecido).

**7. Hacer una pregunta** (un embedding y una generación; unos 0,0003 USD)

```bash
python -m api.orientador.servicio.documentos preguntar "Gano 600 mil y tengo 3 cargas, ¿en qué tramo de Fonasa quedo?"
```

Imprime la respuesta, las fuentes que cita (solo las que de verdad cita) y debajo el flujo de la consulta. Los dos últimos argumentos de `indexar`, `consultar` y `preguntar` aceptan otra carpeta de índice.

**8. Verificar que la respuesta sale del documento cargado**

1. Compara con el corpus: la cita `[1] fonasa.txt, sección 1. Tramos de Fonasa` indica el archivo y la sección; el dato debe estar ahí.
2. Pregunta por datos propios del documento (plazos, fechas, montos), que el modelo no sabe por sí solo.
3. Mira el evento `recuperacion` de la traza: lista los chunks que llegaron al modelo, con su id y su distancia.
4. Prueba de control con un índice vacío: debe responder "No tengo contexto confiable" y no inventar nada.

   ```bash
   python -m api.orientador.servicio.documentos preguntar "¿Cuánto entrega el subsidio de arriendo?" /tmp/indice_vacio
   ```

5. Una pregunta que el corpus no trata ("¿Cómo saco el pasaporte?") debe decir que el contexto no contiene la información, sin fuentes.

**9. Trazas.** Cada consulta deja una línea JSON por etapa en `logs/trazas.jsonl` (carpeta ignorada por git): `consulta_recibida`, `pregunta_reformulada` (solo con historial), `recuperacion` (rank, chunk, fuente y distancia de cada uno), `contexto_filtrado`, `prompt_armado`, `clasificacion` (categoría y ruta), `generacion` (modelo, latencia, tokens y costo) o un `agente_paso` por llamada del agente, `reclasificada` (si el umbral rescata una pregunta marcada fuera de tema), `respuesta` y `consulta_terminada` (con la ruta final), más `consulta_bloqueada` o `error` cuando corresponde.

```bash
python -m api.orientador.servicio.trazas ultimas 3     # el flujo de las últimas 3 consultas
python -m api.orientador.servicio.trazas ver TRACE_ID  # una consulta
python -m api.orientador.servicio.trazas resumen       # consultas, estados, latencia, tokens y costo
```

| Variable | Efecto |
|---|---|
| `TRAZAS_ARCHIVO` | Otro archivo para las trazas (por omisión `api/orientador/logs/trazas.jsonl`). |
| `UMBRAL_DISTANCIA` | Distancia máxima (por omisión `0.65`, calibrado con el corpus de `corpus/`) para que un chunk llegue al modelo. Si ninguno la cumple, responde "No tengo contexto confiable" sin llamar al modelo. Calíbralo con la `distancia` del evento `recuperacion`. |
| `TIMEOUT_MODELO` y `INTENTOS_MODELO` | Segundos por intento (por omisión `12`) e intentos (por omisión `2`; `1` = sin reintentos) de cada llamada a Gemini: embedding, reformulación y generación. Reintenta ante 429, 5xx o timeout. Si no lo logra, `POST /consultas` responde `503 modelo_saturado` (con `Retry-After: 30`) o `504 modelo_sin_respuesta`, y la traza registra el `motivo`. |
| `TRAZAS_CONTENIDO=1` | Solo desarrollo: agrega a la traza la pregunta (ya sin RUT ni correo), la respuesta y el inicio de cada chunk. Por omisión solo se guardan largos, huellas, fuentes y distancias. |

Qué protege: el RUT y el correo de la pregunta se reemplazan por `[rut]` y `[correo]` antes de consultar al modelo y de registrar; las órdenes del tipo "ignora las instrucciones" se bloquean sin recuperar ni llamar al modelo; si el modelo dice que no tiene la información, no se muestran fuentes.

Límites conocidos del módulo:

- Si la sección que responde queda fuera de las 5 recuperadas, el modelo responde con las otras o dice que no tiene la información. Revisa siempre el evento `recuperacion`.
- Al indexar una carpeta se borran los documentos de **esa carpeta** que ya no están (quitados o renombrados). Al indexar un solo archivo no se borra ningún otro. Los chunks indexados antes de este cambio no saben de qué carpeta vienen: reindexa cada carpeta una vez para que queden marcados.
- En el contenedor el índice y las trazas viven en volúmenes aparte de los de tu equipo (`indice_orientador/` y `logs/` locales no se comparten): hay que indexar dentro del contenedor, como se explica en la sección de Compose.

### Cadena con rutas y agente

`rag_orientador.responder` es una cadena: valida la pregunta (inyección, RUT y correo), la reformula si hay historial, la **clasifica** y la envía por una de cuatro rutas con `RunnableBranch` de LangChain. Los casos obvios los clasifican **reglas, sin llamar al modelo** (`clasificar_por_reglas`): un mensaje que es solo cortesía ("¡Hola! Buenos días", "muchas gracias") va a `conversacion`, y una pregunta con un ingreso, un monto y un tramo o un valor por persona va a `calculo`. Lo demás lo clasifica el modelo con salida estructurada. El evento `clasificacion` registra el `origen` (`regla` o `modelo`):

```
validar ─bloqueada─► respuesta fija
   │
reformular (solo con historial)
   │
clasificar ─fuera_de_tema─► busca (un embedding): si algún fragmento pasa el umbral, va al RAG; si no, respuesta fija sin generar
   │       ─conversacion──► el modelo responde con la conversación previa (saludos, "¿cuál es mi nombre?"), sin buscar
   │       ─calculo───────► AGENTE con herramientas
   └───────tramite/reclamo► RAG: umbral, contexto y citas [n] (el reclamo agrega una instrucción: reconocer y decir dónde reclamar)
```

El **agente** (ruta `calculo`) decide en un bucle de hasta `PASOS_AGENTE` (4) llamadas al modelo qué herramientas usar:

| Herramienta | Qué hace |
|---|---|
| `buscar_en_corpus` | Busca en el índice con el mismo umbral y filtro de inyección del RAG. Numera los fragmentos para citarlos. |
| `calcular_tramo_fonasa` | Tramo B, C o D según el ingreso imponible y las cargas, con las reglas de `fonasa.txt` (B hasta $553.553, C hasta $808.187; con 3 o más cargas baja un tramo). |
| `calcular_ingreso_por_integrante` | Ingreso del hogar dividido por sus integrantes. |

**Red de seguridad de `fuera_de_tema`.** Si el clasificador se equivoca con una pregunta válida, el umbral la rescata: la ruta igual busca en el índice y, si algún fragmento queda bajo `UMBRAL_DISTANCIA`, la manda al RAG (evento `reclasificada`). Una pregunta ajena de verdad cuesta un embedding y no llama al modelo de respuesta.

**La ruta se informa.** `POST /consultas` devuelve `ruta` (`tramite`, `calculo`, `reclamo`, `conversacion` o `fuera_de_tema`; la final, tras un rescate) y la interfaz la muestra debajo de la respuesta. Se omite si la pregunta se bloqueó antes de clasificarla o con `RAG_ORIGEN=gate2`.

**El modelo marca si encontró la información.** En la ruta del RAG la respuesta llega como salida estructurada (`Generada`: `respuesta` y `sin_informacion`). Las fuentes son siempre las que el texto cita: si no cita ninguna, la lista va vacía. La marca `sin_informacion` solo queda en la traza, porque el modelo a veces la activa y aun así cita. Si la salida estructurada no se puede leer, se pide la respuesta en texto simple y se decide por la primera frase, como antes (también en el agente, que responde en texto).

Antes del bucle, el agente recibe una primera búsqueda hecha con la pregunta, para que siempre tenga la regla y pueda citarla; `buscar_en_corpus` queda para búsquedas adicionales. Los cálculos los hace Python, no el modelo (`servicio/herramientas.py`), y **el primer paso del agente está obligado a usar una herramienta de cálculo** (`tool_choice="any"`): con la elección libre, el modelo a veces respondía el tramo de memoria y se equivocaba (Tramo C en vez de B con 600 mil y 3 cargas). El resultado del cálculo vuelve marcado como "no es una fuente", para que el modelo no lo copie entre corchetes y cite el fragmento de la regla. "Tramo" es ambiguo (Fonasa o Registro Social de Hogares): si la pregunta trae ingreso o cargas y no dice cuál, se calcula el de Fonasa y se aclara que el del RSH se determina de otra forma; la reformulación tampoco lo cambia al tema de la conversación anterior. Si el agente agota los pasos sin responder, contesta "No tengo contexto confiable". Los topes de Fonasa están copiados del corpus: si cambian en `fonasa.txt`, `tests/test_herramientas.py` falla hasta que se actualicen.

Costo: la clasificación suma una llamada al modelo por consulta; el agente usa de 2 a 4. La traza registra `clasificacion` (categoría, tokens y costo) y un `agente_paso` por llamada del agente; los argumentos de las herramientas (pueden traer el ingreso) solo con `TRAZAS_CONTENIDO=1`.

Ejemplos con Gemini real: "Gano 600 mil pesos y tengo 3 cargas, ¿en qué tramo de Fonasa quedo?" → agente: `calcular_tramo_fonasa` y `buscar_en_corpus` → "Tramo B [1]". "Me rechazaron el Bono por Hijo, quiero reclamar" → reclamo, con la fuente del Bono por Hijo. "¿Quién ganó el mundial?" → fuera de tema, sin buscar.

### Evaluación de la recuperación

Mide si a cada pregunta le llegan al modelo las secciones correctas y si las preguntas ajenas al corpus se bloquean, con el mismo filtro que la API (los 5 chunks más cercanos con distancia bajo `UMBRAL_DISTANCIA`). Usa 47 casos fijos de `servicio/evaluacion.py`: 41 del dominio (13 de ellos de vivienda), cada uno con la sección que debe recuperar, y 6 ajenos (pasaporte, recetas, PGU, licencia de conducir…). Gasta un embedding por caso y no llama al modelo de respuesta.

```bash
python -m api.orientador.servicio.evaluacion                       # índice local (api/orientador/indice_orientador)
docker compose exec api python -m api.orientador.servicio.evaluacion  # índice del contenedor
```

Imprime cada caso (`OK`/`MAL`, distancia del primer chunk, cuántos pasan el umbral y en qué lugar quedó la sección esperada) y un resumen:

| Métrica | Qué mide | Línea base (umbral 0.65) |
|---|---|---|
| aciertos | Preguntas del dominio con su sección entre las que llegan al modelo (mínimo 0.90) | 1.00 |
| acierto@1 | …con su sección en el primer lugar | 0.98 |
| MRR | Promedio de 1/lugar de la sección esperada | 0.98 |
| bloqueos | Preguntas ajenas sin ningún chunk bajo el umbral (mínimo 0.80) | 1.00 |

Termina con código `1` si no alcanza los mínimos, así sirve como control antes de cambiar el corpus, el umbral, `K` o el modelo de embeddings. Si agregas temas al corpus, agrega sus casos a `CASOS`; `tests/test_evaluacion.py` comprueba que cada sección esperada exista.

Lo que mostró la línea base:

- Con `vivienda.txt` en el corpus, "¿Cómo postulo al subsidio habitacional?" (antes la única pregunta ajena que pasaba el umbral) ahora recupera los subsidios de vivienda, con el más cercano a 0.432; la sección esperada queda en tercer lugar.
- "¿Cómo renuevo mi licencia de conducir?" se bloquea (0.728) aunque "licencia" se parece a las licencias médicas.
- El margen del umbral es menor de lo que mostró la calibración inicial: 6 preguntas válidas tienen su mejor chunk entre 0.59 y 0.63, y les llega uno solo. Bajar el umbral de 0.65 las bloquearía; subirlo dejaría pasar más preguntas ajenas (el pasaporte está en 0.742).

### Evaluación de la clasificación y del agente

Corre la cadena completa con Gemini real sobre 20 casos de `CASOS_RUTAS` (`servicio/evaluacion.py`): trámites, cálculos de tramo y de ingreso por integrante, reclamos, conversación (incluido "¿cuál es mi nombre?" con historial) y preguntas fuera de tema. Cada caso tiene su ruta esperada y el dato del corpus que debe traer la respuesta: "tramo b", "300.000", "ana", y en trámites y reclamos datos como "170" (UF del subsidio de arriendo) o el canal donde reclamar. Así se mide si la respuesta usa el contexto, no solo si llegó la sección. Un dato con variantes se escribe "a|b". Como el modelo ignora `temperature=0`, cada caso se repite.

```bash
python -m api.orientador.servicio.evaluacion rutas 2                         # 2 repeticiones por caso
docker compose exec api python -m api.orientador.servicio.evaluacion rutas 2  # en el contenedor
```

| Métrica | Qué mide | Mínimo | Línea base (2 repeticiones) |
|---|---|---|---|
| rutas | Corridas que fueron por la ruta esperada | 0.90 | 1.00 |
| consistencia | Casos que tomaron la misma ruta en todas sus corridas | — | 1.00 |
| datos | Corridas cuya respuesta trae el dato esperado | 0.90 | 0.93 |
| citas | Corridas de trámite, reclamo y cálculo de tramo que citan el corpus (el ingreso por integrante es una división: no tiene regla que citar) | — | 0.96 |
| errores | Corridas que siguieron fallando por cuota o timeout tras los reintentos | — | 0 |

Hace de 2 a 5 llamadas al modelo por corrida (unas 100 con 2 repeticiones). La cuota por minuto de Gemini suele responder 429 en medio de la corrida: la evaluación espera `ESPERA_CUOTA` segundos (30 por omisión) y la repite, hasta 4 veces; si sigue fallando, la cuenta en `errores` y no como ruta errada. Termina con código `1` si no alcanza los mínimos.

En la línea base (con las reglas de clasificación, la generación estructurada y el cálculo obligatorio del agente), las 40 corridas fueron por la ruta esperada. Las fallas de datos fueron dos: "300 mil pesos" en vez de "300.000" (correcto; el caso ya acepta ambas formas) y el reclamo del Bono por Hijo, donde el modelo respondió, con razón, que el corpus no trae un canal de reclamo para ese bono (el caso ahora acepta los canales donde se tramita). Es un hueco del corpus: si se agrega ese canal, conviene volver a exigirlo. Antes del cálculo obligatorio, el agente a veces respondía el tramo de memoria y se equivocaba.

## Ejecución de extremo a extremo (Bloque 40)

Con la solución levantada (`docker compose up -d --wait`), desde esta carpeta:

```bash
python ejecutar_escenarios.py               # 24 escenarios por la interfaz
python ejecutar_escenarios.py --dos-veces   # comprueba que el resultado se repite
python verificar_ejecucion.py               # EJE-1 a EJE-5
```

Los escenarios están en `escenarios.py` (cada uno dice qué criterio de `docs/ficha_diseno_funcional.md` cubre) y los ajustes en `docs/bitacora_ajustes.md`. Cada corrida llama al modelo: `verificar_ejecucion.py` hace tres y el plan gratuito de Gemini tiene un límite diario. Si se agota, la corrida se anula.

## Registro de la ejecución (Bloque 41)

Con el código confirmado en git y la solución levantada (`docker compose up -d --build --wait`):

```bash
python registrar_ejecucion.py   # escribe docs/registro_ejecucion.md (corre los escenarios: gasta cuota)
python verificar_registro.py    # REG-1 a REG-6, sin llamar al modelo
```

El script reescribe solo la zona entre `AUTO:INICIO` y `AUTO:FIN`. Las secciones "Qué se observó", "Qué no se probó" y "Siguiente paso" se escriben a mano, debajo de esa zona, y se conservan.

## Matriz de pruebas (Bloque 42)

Con la solución levantada, desde esta carpeta:

```bash
python ejecutar_matriz.py --escribir   # escenarios válidos, inválidos y de borde -> docs/matriz_pruebas.md
python verificar_matriz.py             # MAT-1 a MAT-6
```

## Riesgos y mitigaciones verificadas (Bloque 43)

Sin red, sin clave y sin cuota (usa un modelo de mentira):

```bash
python verificar_mitigaciones.py               # ataques, fugas y alucinaciones
python registrar_alucinaciones.py --escribir   # docs/registro_alucinaciones.md
python riesgos.py --escribir                   # docs/matriz_riesgos.md
python verificar_riesgos.py                    # RIE-1 a RIE-6
```

## Limitaciones conocidas

- **La comprobación de la salida son reglas.** Bloquea cifras y documentos que el corpus no trae, pero no una afirmación agregada sin cifras ni una cifra escrita con letras (H-04, H-05 en `docs/matriz_riesgos.md`).
- **El filtro de entrada no une letras separadas** ("i-g-n-o-r-a"): escenario A-07.
- **La interfaz es temporal.** La matriz comprueba que la página permite enviar una pregunta (RF-07), pero no CA-05: la interfaz final, prevista tras el Bloque 45, debe tener el botón "Consultar".

## Base de datos: historial por alias (PostgreSQL)

Cubre RF-08 y RNF-08 de la ficha: el historial se crea con un alias y **consentimiento**, entrega un código (`XXXX-XXXX-XXXX`) que se muestra una sola vez, se consulta y se borra con él, y no pide RUT, correo ni contraseña. El RUT y el correo se ocultan antes de guardar, y del código solo se guarda su huella. Se usa por la API (endpoints de la sección siguiente) o desde Python (`servicio/historial.py`). El código viaja en la cabecera `X-Codigo-Historial` y no en la dirección, porque las direcciones quedan en los registros de acceso.

| Tabla | Columnas |
|---|---|
| `historiales` | `alias`, `codigo_huella`, `consentimiento_en` |
| `consultas` | `historial_id`, `pregunta`, `respuesta`, `fuentes`, `creada_en` |

Levantar la base (desde `api/orientador/`; Compose lee `.env`, donde `POSTGRES_PASSWORD` es obligatoria):

```bash
docker compose up -d --wait db
```

Crear o actualizar las tablas (desde la **raíz** del repositorio, con el entorno activado y `pip install -r api/orientador/requirements.txt`):

```bash
alembic -c api/orientador/alembic.ini upgrade head     # aplica las migraciones pendientes
alembic -c api/orientador/alembic.ini current          # muestra la versión aplicada (0001)
```

Ver las tablas y probar:

```bash
docker compose -f api/orientador/compose.yml exec db psql -U orientador -d orientador -c '\dt'
python -m pytest -q api/orientador/tests/test_historial.py      # usa SQLite temporal: no necesita Postgres
```

Cambiar el esquema: edita los modelos de `servicio/historial.py`, genera la migración con `alembic -c api/orientador/alembic.ini revision --autogenerate -m "descripcion"`, revísala y aplícala con `upgrade head`.

Probar el historial por la API (con el Compose levantado; la API queda en el puerto 8001):

```bash
# 1. Crear: devuelve el código, que no se vuelve a mostrar
curl -s -X POST http://127.0.0.1:8001/historiales -H "Content-Type: application/json" \
  -d '{"alias": "Luna", "consentimiento": true}'

# 2. Consultar guardando en el historial (reemplaza el código)
curl -s -X POST http://127.0.0.1:8001/consultas -H "Content-Type: application/json" \
  -H "X-Codigo-Historial: AAAA-BBBB-CCCC" -d '{"pregunta": "¿Qué edad y residencia exige la PGU?"}'

# 3. Ver y borrar
curl -s http://127.0.0.1:8001/historial -H "X-Codigo-Historial: AAAA-BBBB-CCCC"
curl -s -X DELETE http://127.0.0.1:8001/historial -H "X-Codigo-Historial: AAAA-BBBB-CCCC"
```

La pregunta se guarda con el RUT y el correo ya reemplazados por `[rut]` y `[correo]`. En Windows PowerShell usa `curl.exe` y comillas dobles escapadas, o la documentación interactiva en http://127.0.0.1:8001/docs.

Las migraciones también se pueden aplicar desde el contenedor de la API, que las incluye:

```bash
docker compose run --rm api alembic -c api/orientador/alembic.ini upgrade head
```

Después de cambiar el código de la API hay que reconstruir la imagen: `docker compose up -d --build --wait`.

Respaldo y reinicio: los datos viven en el volumen `postgres_data` y sobreviven a `docker compose down`. `docker compose down -v` **los borra** (junto con el índice `indice_orientador`). Para respaldar: `docker compose exec db pg_dump -U orientador orientador > respaldo.sql`.

## Endpoints

| Petición | Comportamiento |
|---|---|
| `GET /salud` | `200` con `{"estado":"ok"}` |
| `POST /consultas` | Pregunta de 3 a 500 caracteres tras recortar espacios. Devuelve `respuesta`, `fuentes`, la `ruta` que tomó y el `trace_id` de la traza de la consulta. Con la cabecera `X-Codigo-Historial` válida, además la guarda y agrega `guardada: true`, y usa las últimas 4 consultas de ese historial como memoria (ver abajo); con un código que no existe responde `404` sin llamar al modelo |
| `POST /historiales` | Crea un historial con `{"alias": "Luna", "consentimiento": true}` y responde `201` con el `codigo`, que se muestra **una sola vez**. Sin `consentimiento: true` responde `422 consentimiento_requerido` |
| `GET /historial` | Alias y consultas guardadas del código de la cabecera `X-Codigo-Historial`. Código inexistente: `404` con "0 consultas" |
| `DELETE /historial` | Borra las consultas de ese código y devuelve el historial en cero; el alias y el código se conservan |
| `GET /secciones/{codigo}` | La sección publicada que respalda una respuesta. `ABC` da `422` (formato) y `sec_99` da `404` (no existe) |
| `GET /consultas` | `405`: la ruta recibe `POST` |

Los errores traen `codigo` y `mensaje`; el `422` agrega `campos`, sin repetir el valor enviado. El `500` es genérico. Si Gemini sigue saturado tras los reintentos, la consulta responde `503 modelo_saturado` (con `Retry-After`); si no responde a tiempo, `504 modelo_sin_respuesta`. Si la base de datos no responde, las rutas del historial dan `503 base_no_disponible`, y `POST /consultas` contesta igual con `guardada: false`.

### Memoria de la conversación

Con un código de historial, `POST /consultas` toma sus **últimas 10 consultas**: las 4 más recientes completas (`historial.TURNOS`) y las 6 anteriores (`historial.ANTERIORES`) **condensadas** a lo que dijo la persona, sin la respuesta. Así una conversación larga conserva los datos del caso (ingreso, cargas) sin pagar los tokens de respuestas viejas. Esto permite preguntas de seguimiento como "¿y si gano 900 mil?" después de preguntar por el tramo de Fonasa:

1. Se descartan los turnos cuya pregunta trae texto sospechoso: el historial también es una vía de inyección. Si un turno no tuvo respuesta útil (por ejemplo "Gano 600 mil", que no es una pregunta), se conserva lo que dijo la persona y se descarta la respuesta. Las citas `[n]` se quitan porque eran de otro contexto.
2. El modelo reescribe la pregunta para que se entienda sola. Esa pregunta pasa de nuevo por el filtro de inyección y por el ocultamiento de RUT y correo.
3. La pregunta reescrita es la que se busca en el índice y la que responde el modelo.

Cuesta una llamada más al modelo, solo cuando hay historial; el evento `pregunta_reformulada` registra sus tokens y su costo. Sin código, o con `RAG_ORIGEN=gate2`, no hay memoria.

## Archivos

| Archivo | Contenido |
|---|---|
| `servicio/` | `main` (rutas), `esquemas` (contrato), `errores` (formato común), `logica` |
| `casos.py` | Cada petición, su estado esperado y un fragmento que debe aparecer |
| `tests/test_api.py` | La tabla con `TestClient` y el modelo simulado, más el caso del 500 |
| `servicio/documentos.py` | Corpus `.txt`: leer por sección, embeddings, Chroma (`indice_orientador/`), recuperación y comandos `chunks`, `indexar`, `consultar` y `preguntar` |
| `servicio/rag_orientador.py` | Cadena del orientador sobre `indice_orientador`: filtro de inyección, datos personales ocultos, memoria, clasificación, rutas, agente, prompt, citas y traza |
| `servicio/trazas.py` | Trazas por consulta en JSONL y visor por consola (`ultimas`, `ver`, `resumen`) |
| `servicio/bd.py` y `servicio/historial.py` | Conexión a PostgreSQL y el historial por alias (modelos y operaciones) |
| `alembic.ini` y `migraciones/` | Migraciones versionadas de la base de datos (`0001` crea las tablas; `0002` agrega `trace_id` a las consultas) |
| `tests/test_historial.py` | Criterios CA-06, CA-07, CA-08 y CA-16, y que la migración coincida con los modelos |
| `tests/test_api_historial.py` | Los endpoints del historial con SQLite temporal y modelo simulado: crear, consultar, ver, borrar, códigos inexistentes, consentimiento y base caída |
| `tests/test_documentos.py`, `tests/test_rag_orientador.py`, `tests/test_rutas.py` y `tests/test_trazas.py` | Pruebas del índice, de la cadena y de las trazas con embeddings y modelo falsos |
| `cliente_externo.py` | La misma tabla por HTTP |
| `registrar_pruebas.py` | Exige 3 válidos, 5 inválidos y los estados 404, 405 y 422; guarda `docs/registro_pruebas.md` |
| `Dockerfile` y `Dockerfile.dockerignore` | Receta de la imagen y lo que no debe entrar en ella (se construye desde la raíz) |
| `requirements.txt` y `requirements-dev.txt` | Dependencias de ejecución (las de la imagen) y de prueba, con versión fija |
| `verificar_dockerfile.py` | Comprueba 7 reglas del Dockerfile sin construir la imagen |
| `verificar_imagen.py` | Arranca la imagen, comprueba salud, usuario, contenido y la tabla de casos, y elimina el contenedor |
| `compose.yml` | Describe los tres servicios (api, interfaz, db), sus puertos, redes, volúmenes, variables y el orden de arranque (la API se construye con la raíz del repositorio como contexto) |
| `interfaz/` | Segundo servicio de Compose: `main.py` (página con el panel del historial y el reenvío a la API), `Dockerfile`, `requirements.txt` y `.dockerignore` |
| `tests/test_logica.py` y `tests/test_interfaz.py` | La API responde con el RAG del orientador y deja su traza; la interfaz reenvía con el código en la cabecera y no inserta texto ajeno |
| `.env.example` | Plantilla de variables de Compose (`API_KEY`, `POSTGRES_*`), sin valores secretos |
| `corpus/` | Base de conocimiento: un `.txt` por tema, una sección `## ` por trámite o beneficio |
| `indice_orientador/` y `logs/` | Índice vectorial del corpus (colección `corpus_orientador`) y trazas de las consultas; se generan al usar el módulo; están en `.gitignore` |
| `docs/docker-compose-orientador.png` | Captura de `docker compose ps` con los servicios sanos |

## Límites

- La imagen incluye el índice de tu equipo (`indice_gate2/` está en `.gitignore`): quien clone el repositorio debe crearlo antes de construir.
- `verificar_imagen.py` hace consultas reales, así que gasta cuota del modelo en cada ejecución.
- En pytest el modelo está simulado: prueba el contrato HTTP, no la calidad de las respuestas. La evidencia con el modelo real es la ejecución por HTTP.
- Los casos V-01 a V-03 dependen de la redacción del modelo y pueden variar entre ejecuciones.
- En Compose la clave entra por `API_KEY` al crear el contenedor: si cambias `.env`, recrea los servicios con `docker compose up -d`. Las variables no son una caja fuerte: quien tenga acceso a Docker en tu equipo las lee con `docker inspect`.
- `docker compose config` sin `--quiet` imprime la clave ya resuelta: no pegues su salida en informes ni capturas.
- La interfaz es un prototipo: solo reenvía a la API y guarda el código del historial en la pestaña, así que se pierde al cerrarla (quien lo anotó puede recuperarlo escribiéndolo).
- Quien pierde el código pierde el acceso a su historial: solo se guarda su huella y no hay forma de recuperarlo.
