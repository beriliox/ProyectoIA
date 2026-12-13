"""Endpoints del historial por alias (CA-06, CA-07, CA-08). SQLite temporal y modelo simulado: sin Postgres ni clave."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.orientador.servicio import bd, logica
from api.orientador.servicio.historial import Base
from api.orientador.servicio.main import app

CABECERA = "X-Codigo-Historial"
PREGUNTA = "¿Qué edad exige la PGU? Soy ana.perez@example.com, RUT 11.111.111-1"


def cliente_con(url, monkeypatch, llamadas):
    motor = create_engine(url)

    def sesion():
        with Session(motor) as s:
            yield s

    def responder(pregunta, turnos=None):
        llamadas.append(pregunta)
        return "Pide 65 anos [1].", ["[1] sec_12"], "trace-prueba", "tramite"

    monkeypatch.setattr(logica, "responder", responder)
    app.dependency_overrides[bd.abrir_sesion] = sesion
    return motor, TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def llamadas():
    return []


@pytest.fixture
def cliente(tmp_path, monkeypatch, llamadas):
    motor, c = cliente_con(f"sqlite:///{tmp_path / 'p.db'}", monkeypatch, llamadas)
    Base.metadata.create_all(motor)
    yield c
    app.dependency_overrides.clear()
    motor.dispose()


@pytest.fixture
def sin_base(tmp_path, monkeypatch, llamadas):  # la base existe pero no tiene tablas: toda consulta falla
    motor, c = cliente_con(f"sqlite:///{tmp_path / 'vacia.db'}", monkeypatch, llamadas)
    yield c
    app.dependency_overrides.clear()
    motor.dispose()


def crear(cliente, alias="Luna"):
    r = cliente.post("/historiales", json={"alias": alias, "consentimiento": True})
    assert r.status_code == 201
    return {CABECERA: r.json()["codigo"]}


def test_ca06_crear_consultar_y_ver_el_historial(cliente):
    llave = crear(cliente)
    r = cliente.post("/consultas", json={"pregunta": PREGUNTA}, headers=llave)
    assert r.status_code == 200 and r.json()["guardada"] is True
    visto = cliente.get("/historial", headers=llave).json()
    assert visto["alias"] == "Luna" and len(visto["consultas"]) == 1
    assert visto["consultas"][0]["fuentes"] == ["[1] sec_12"]
    assert visto["consultas"][0]["trace_id"] == "trace-prueba"  # une la consulta guardada con su traza
    assert "[correo]" in visto["consultas"][0]["pregunta"] and "11.111.111-1" not in visto["consultas"][0]["pregunta"]


def test_ca07_borrar_deja_el_historial_en_cero(cliente):
    llave = crear(cliente)
    cliente.post("/consultas", json={"pregunta": "Hola, que tal?"}, headers=llave)
    r = cliente.delete("/historial", headers=llave)
    assert r.status_code == 200 and r.json()["consultas"] == []
    assert cliente.get("/historial", headers=llave).json()["consultas"] == []


@pytest.mark.parametrize("metodo", ["get", "delete"])
def test_ca08_un_codigo_inexistente_responde_que_no_existe(cliente, metodo):
    r = getattr(cliente, metodo)("/historial", headers={CABECERA: "AAAA-AAAA-AAAA"})
    assert r.status_code == 404 and r.json()["codigo"] == "no_encontrado" and "0 consultas" in r.json()["mensaje"]


def test_consultar_con_un_codigo_inexistente_no_llama_al_modelo(cliente, llamadas):
    r = cliente.post("/consultas", json={"pregunta": "Hola, que tal?"}, headers={CABECERA: "AAAA-AAAA-AAAA"})
    assert r.status_code == 404 and llamadas == []


def test_consultar_sin_codigo_no_guarda_ni_agrega_campos(cliente):
    r = cliente.post("/consultas", json={"pregunta": "Hola, que tal?"})
    assert r.status_code == 200 and "guardada" not in r.json()


@pytest.mark.parametrize("cuerpo, codigo", [
    ({"alias": "Luna", "consentimiento": False}, "consentimiento_requerido"),
    ({"alias": "Luna", "consentimiento": "si"}, "entrada_invalida"),
    ({"alias": "   ", "consentimiento": True}, "entrada_invalida"),
    ({"alias": "Luna"}, "entrada_invalida"),
])
def test_sin_consentimiento_o_con_datos_invalidos_no_se_crea(cliente, cuerpo, codigo):
    r = cliente.post("/historiales", json=cuerpo)
    assert r.status_code == 422 and r.json()["codigo"] == codigo


def test_un_codigo_mal_formado_o_ausente_es_entrada_invalida(cliente):
    assert cliente.get("/historial", headers={CABECERA: "corto"}).status_code == 422
    assert cliente.get("/historial").status_code == 422


def test_sin_base_el_historial_responde_503(sin_base):
    r = sin_base.get("/historial", headers={CABECERA: "AAAA-AAAA-AAAA"})
    assert r.status_code == 503 and r.json()["codigo"] == "base_no_disponible"


def test_sin_base_la_consulta_se_responde_igual_y_avisa_que_no_se_guardo(sin_base, llamadas):
    r = sin_base.post("/consultas", json={"pregunta": "Hola, que tal?"}, headers={CABECERA: "AAAA-AAAA-AAAA"})
    assert r.status_code == 200 and r.json()["guardada"] is False and len(llamadas) == 1


def test_la_consulta_recibe_como_memoria_las_ultimas_consultas_de_su_historial(cliente, monkeypatch):
    llave = crear(cliente)
    for n in range(12):
        cliente.post("/consultas", json={"pregunta": f"pregunta {n}"}, headers=llave)
    recibidos = []
    monkeypatch.setattr(logica, "responder", lambda pregunta, turnos=None: recibidos.append(turnos) or ("ok", [], "t", "tramite"))
    cliente.post("/consultas", json={"pregunta": "¿y si gano 900 mil?"}, headers=llave)
    cliente.post("/consultas", json={"pregunta": "sin codigo, sin memoria"})
    # las 10 ultimas, en orden: las 6 mas antiguas solo con lo que dijo la persona, las 4 ultimas completas
    assert [p for p, _ in recibidos[0]] == [f"pregunta {n}" for n in range(2, 12)]
    assert [r for _, r in recibidos[0][:6]] == [""] * 6
    assert {r for _, r in recibidos[0][6:]} == {"Pide 65 anos [1]."} and recibidos[1] == []
