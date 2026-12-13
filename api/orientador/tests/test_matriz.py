"""El ejecutor de la matriz (Bloque 42): sin red ni servicio."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # los scripts se ejecutan desde api/orientador

from ejecutar_matriz import huella, motivos_de_falla  # noqa: E402


def respuesta(estado, texto, datos=None):
    def json():
        if datos is None:
            raise ValueError("no es JSON")
        return datos

    return SimpleNamespace(status_code=estado, text=texto, json=json)


def test_cumple_cuando_estado_y_contenido_coinciden():
    assert motivos_de_falla({"estado": 200, "contiene": ["30 dias"]}, respuesta(200, "30 dias")) == []


def test_avisa_del_estado_distinto():
    motivos = motivos_de_falla({"estado": 422, "contiene": ["pregunta"]}, respuesta(200, "pregunta"))
    assert motivos == ["estado 200, se esperaba 422"]


def test_avisa_de_lo_que_falta_y_de_lo_que_sobra():
    esperado = {"estado": 200, "contiene": ["a"], "no_contiene": ["b"]}
    assert motivos_de_falla(esperado, respuesta(200, "b")) == ["falta 'a'", "no debia aparecer 'b'"]


def test_compara_las_fuentes_cuando_se_piden():
    r = respuesta(200, "", {"fuentes": ["fonasa.txt"]})
    assert motivos_de_falla({"estado": 200, "fuentes": []}, r) == ["fuentes ['fonasa.txt'], se esperaba []"]


def test_los_motivos_son_una_lista_aunque_la_respuesta_no_sea_json():
    motivos = motivos_de_falla({"estado": 200, "contiene": ["x"], "fuentes": []}, respuesta(500, ""))
    assert motivos and all(isinstance(m, str) for m in motivos)


def test_la_huella_cambia_si_cambia_un_escenario():
    uno = [{"id": "MP-01", "esperado": {"estado": 200}}]
    assert huella(uno) == huella(list(uno))
    assert huella(uno) != huella([{"id": "MP-01", "esperado": {"estado": 201}}])
