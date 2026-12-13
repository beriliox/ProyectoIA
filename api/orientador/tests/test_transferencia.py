"""El verificador de la prueba de transferencia (Bloque 45), con datos inventados solo dentro de la prueba."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verificar_transferencia as v  # noqa: E402


def datos(monkeypatch, pasadas, observaciones):
    monkeypatch.setattr(v.t, "LECTOR", "persona de prueba")
    monkeypatch.setattr(v.t, "PASADAS", pasadas)
    monkeypatch.setattr(v.t, "OBSERVACIONES", observaciones)


PASADA = {"numero": 1, "minutos": 20, "preguntas_al_autor": 0, "llego_a_respuesta": True}
OBS = {"id": "T-01", "pasada": 1, "momento": "m", "que_paso": "q", "pregunto": False, "causa": "documentacion",
       "arreglo": "a", "estado": "resuelta", "verificacion": ("docs/api.md", "Referencia de la API")}


def test_sin_prueba_hecha_no_pasa(monkeypatch):
    datos(monkeypatch, [], [])
    assert not v.estructura()[0] and not v.meta_cumplida()[0] and not v.arreglos_aplicados()[0]


def test_una_pasada_limpia_pasa(monkeypatch):
    datos(monkeypatch, [PASADA], [OBS])
    for regla in (v.estructura, v.meta_cumplida, v.preguntas_coherentes, v.arreglos_aplicados, v.productos_declarados):
        assert regla()[0], regla.__name__


def test_se_detecta_la_pregunta_sin_observacion_y_el_arreglo_que_no_esta(monkeypatch):
    datos(monkeypatch, [{**PASADA, "preguntas_al_autor": 1}], [{**OBS, "verificacion": ("docs/api.md", "frase que nadie escribio")}])
    assert not v.preguntas_coherentes()[0] and not v.arreglos_aplicados()[0]
    datos(monkeypatch, [PASADA], [{**OBS, "causa": "producto"}])
    assert not v.productos_declarados()[0]
