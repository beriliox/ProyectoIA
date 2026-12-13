"""La misma tabla de casos, desde dentro. El modelo se simula: no usa la clave ni gasta cuota."""

import pytest
from fastapi.testclient import TestClient

from api.orientador.casos import CASOS, ejecutar_caso
from api.orientador.servicio import logica
from api.orientador.servicio.main import app

SIMULADAS = {
    "¿Qué edad y residencia exige la PGU?": ("Pide 65 anos [1].", ["[1] sec_12 https://www.spensiones.cl"]),
    "¿Cómo saco el pasaporte?": ("No tengo esa informacion.", []),
    "¿Tengo derecho al Subsidio Único Familiar?": ("Confirmalo en la municipalidad [1].", ["[1] sec_10"]),
}


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setattr(logica, "responder", lambda pregunta, turnos=None: (*SIMULADAS[pregunta], "trace-prueba", "tramite"))
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso, cliente):
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert ok, f"{caso['id']}: esperado {caso['estado']} con {caso['contiene']!r}; obtenido {estado}: {cuerpo[:180]}"


def test_error_interno_es_generico(cliente, monkeypatch):
    def fallar(_pregunta, _turnos=None):
        raise RuntimeError("clave secreta ficticia")

    monkeypatch.setattr(logica, "responder", fallar)
    r = cliente.post("/consultas", json={"pregunta": "Hola, que tal?"})
    assert r.status_code == 500
    assert r.json() == {"codigo": "error_interno", "mensaje": "Ocurrio un error inesperado."}


@pytest.mark.parametrize("motivo, estado, codigo", [("saturado", 503, "modelo_saturado"),
                                                    ("sin_respuesta", 504, "modelo_sin_respuesta")])
def test_gemini_no_disponible_responde_503_o_504_y_no_500(cliente, monkeypatch, motivo, estado, codigo):
    from api.orientador.servicio.rag_orientador import ModeloNoDisponible

    def fallar(_pregunta, _turnos=None):
        raise ModeloNoDisponible(motivo)

    monkeypatch.setattr(logica, "responder", fallar)
    r = cliente.post("/consultas", json={"pregunta": "Hola, que tal?"})
    assert r.status_code == estado and r.json()["codigo"] == codigo
    assert (r.headers.get("retry-after") == "30") == (estado == 503)  # solo al saturado se le sugiere esperar


def test_la_respuesta_informa_la_ruta(cliente):
    cuerpo = cliente.post("/consultas", json={"pregunta": "¿Cómo saco el pasaporte?"}).json()
    assert cuerpo["ruta"] == "tramite"
