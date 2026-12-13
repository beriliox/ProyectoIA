import pytest

from api.orientador.servicio import rag_orientador


@pytest.fixture(autouse=True)
def sin_umbral(monkeypatch):
    # Los embeddings falsos dan distancias de ~40, no de ~0.5 como Gemini: el umbral real lo descartaria todo.
    # Las pruebas del umbral lo pasan explicito a responder().
    monkeypatch.setattr(rag_orientador, "UMBRAL", float("inf"))


@pytest.fixture(autouse=True)
def clasificacion_tramite(monkeypatch):
    # Los modelos falsos no saben clasificar: por omision toda pregunta va por la ruta del RAG (tramite).
    # Las pruebas de las rutas (test_rutas.py) fijan otra categoria. Las reglas tambien se apagan: cada prueba
    # elige su ruta, aunque la pregunta traiga un saludo o un ingreso.
    monkeypatch.setattr(rag_orientador, "clasificar", lambda pregunta, modelo, previos=(): ("tramite", None))
    monkeypatch.setattr(rag_orientador, "clasificar_por_reglas", lambda original, buscada: None)
