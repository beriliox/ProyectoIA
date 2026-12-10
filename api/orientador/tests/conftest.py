import pytest

from api.orientador.servicio import rag_pdf


@pytest.fixture(autouse=True)
def sin_umbral(monkeypatch):
    # Los embeddings falsos dan distancias de ~40, no de ~0.5 como Gemini: el umbral real lo descartaria todo.
    # Las pruebas del umbral lo pasan explicito a responder().
    monkeypatch.setattr(rag_pdf, "UMBRAL", float("inf"))
