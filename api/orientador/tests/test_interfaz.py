"""La interfaz solo reenvia a la API: el codigo del historial va en una cabecera y el HTML no inserta texto ajeno."""

import importlib.util
import io
import json
import urllib.error
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ruta = Path(__file__).resolve().parents[1] / "interfaz" / "main.py"
especificacion = importlib.util.spec_from_file_location("interfaz_main", ruta)
interfaz = importlib.util.module_from_spec(especificacion)
especificacion.loader.exec_module(interfaz)

CABECERA = "X-Codigo-Historial"


class Respuesta:
    def __init__(self, cuerpo, estado=200):
        self._cuerpo, self.status = json.dumps(cuerpo).encode(), estado

    def read(self):
        return self._cuerpo

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@pytest.fixture
def api(monkeypatch):
    """Reemplaza urlopen y anota lo que la interfaz le envia a la API."""
    visto = {}

    def urlopen(peticion, timeout):
        visto.update(url=peticion.full_url, metodo=peticion.get_method(), cabeceras=dict(peticion.header_items()),
                     cuerpo=peticion.data)
        return visto["respuesta"]

    monkeypatch.setattr(interfaz.urllib.request, "urlopen", urlopen)
    visto["respuesta"] = Respuesta({"ok": True})
    return visto


@pytest.fixture
def cliente():
    return TestClient(interfaz.app)


def test_preguntar_reenvia_la_pregunta_y_el_codigo_en_la_cabecera(api, cliente):
    r = cliente.get("/preguntar", params={"texto": "¿Debo postular?"}, headers={CABECERA: "AAAA-BBBB-CCCC"})
    assert r.status_code == 200
    assert api["url"].endswith("/consultas") and api["metodo"] == "POST"
    assert json.loads(api["cuerpo"]) == {"pregunta": "¿Debo postular?"}
    assert api["cabeceras"]["X-codigo-historial"] == "AAAA-BBBB-CCCC"
    assert "AAAA-BBBB-CCCC" not in api["url"]  # el codigo nunca va en la direccion


def test_preguntar_sin_codigo_no_envia_la_cabecera(api, cliente):
    cliente.get("/preguntar", params={"texto": "hola que tal"})
    assert "X-codigo-historial" not in api["cabeceras"]


def test_crear_ver_y_borrar_se_reenvian_con_su_metodo(api, cliente):
    cliente.post("/historiales", json={"alias": "Luna", "consentimiento": True})
    assert (api["metodo"], api["url"].endswith("/historiales")) == ("POST", True)
    assert json.loads(api["cuerpo"]) == {"alias": "Luna", "consentimiento": True}
    cliente.get("/historial", headers={CABECERA: "AAAA-BBBB-CCCC"})
    assert (api["metodo"], api["url"].endswith("/historial")) == ("GET", True)
    cliente.delete("/historial", headers={CABECERA: "AAAA-BBBB-CCCC"})
    assert api["metodo"] == "DELETE" and api["cabeceras"]["X-codigo-historial"] == "AAAA-BBBB-CCCC"


def test_un_error_de_la_api_se_transmite_sin_cambios(api, cliente):
    cuerpo = {"codigo": "no_encontrado", "mensaje": "No existe un historial con ese codigo: 0 consultas."}
    api["respuesta"] = urllib.error.HTTPError("http://api", 404, "x", {}, io.BytesIO(json.dumps(cuerpo).encode()))
    r = cliente.get("/historial", headers={CABECERA: "AAAA-AAAA-AAAA"})
    assert r.status_code == 404 and r.json() == cuerpo


def test_sin_api_responde_502(monkeypatch, cliente):
    def caida(peticion, timeout):
        raise OSError("sin red")

    monkeypatch.setattr(interfaz.urllib.request, "urlopen", caida)
    r = cliente.get("/historial", headers={CABECERA: "AAAA-AAAA-AAAA"})
    assert r.status_code == 502 and r.json()["codigo"] == "api_no_disponible"


def test_la_fuente_citada_se_pide_a_la_api(api, cliente):
    cliente.get("/fuentes/fonasa.txt/1")
    assert (api["metodo"], api["url"].endswith("/fuentes/fonasa.txt/1")) == ("GET", True)


def test_la_pagina_no_inserta_texto_ajeno_como_html():
    codigo = "".join(p.read_text(encoding="utf-8") for p in (ruta.parent / "web" / "src").rglob("*.tsx"))
    assert codigo and "innerHTML" not in codigo and "dangerouslySetInnerHTML" not in codigo
