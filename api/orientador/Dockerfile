# Se construye desde la raiz del repositorio, que es donde estan src/, el corpus y el indice:
#   docker build -f api/orientador/Dockerfile -t orientador:0.1 .
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY api/orientador/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 10001 app

COPY src/servicio_rag.py src/servicio_rag.py
COPY corpus_tramites.txt corpus_tramites.txt
COPY api/orientador/__init__.py api/orientador/__init__.py
COPY api/orientador/servicio/ api/orientador/servicio/
COPY api/orientador/alembic.ini api/orientador/alembic.ini
COPY api/orientador/migraciones/ api/orientador/migraciones/
COPY --chown=app:app indice_gate2/ indice_gate2/
RUN mkdir docs && chown app:app docs
# Carpeta del indice vectorial del corpus: el volumen "indice_orientador" de compose.yml hereda este dueno,
# asi el usuario sin privilegios puede escribir en el.
RUN mkdir -p api/orientador/indice_orientador && chown app:app api/orientador/indice_orientador
# Carpeta de las trazas de cada consulta (volumen "trazas" de compose.yml)
RUN mkdir -p api/orientador/logs && chown app:app api/orientador/logs

USER app

EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request as u; \
u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["uvicorn", "api.orientador.servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
