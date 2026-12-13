"""El verificador de decisiones y limitaciones (Bloque 45), y el comportamiento que las limitaciones declaran."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verificar_decisiones as v  # noqa: E402


def test_los_documentos_del_proyecto_son_coherentes():
    decisiones, filas = v.leer_decisiones(), v.leer_limitaciones()
    for regla, dato in ((v.decisiones_completas, decisiones), (v.costos_reales, decisiones),
                        (v.readme_cita, decisiones), (v.limitaciones_completas, filas),
                        (v.limitaciones_utiles, filas), (v.readme_limitaciones, filas)):
        ok, evidencia = regla(dato)
        assert ok, evidencia


def test_una_limitacion_declarada_y_no_registrada_se_nombra():
    filas = v.leer_limitaciones()
    filas.pop("LIM-01")
    ok, evidencia = v.limitaciones_completas(filas)
    assert not ok and "ataques:A-07" in evidencia


def test_una_decision_sin_costo_no_pasa():
    ok, evidencia = v.decisiones_completas({"D-01": {"Estado": "vigente"}})
    assert not ok and "Costo" in evidencia


def test_un_id_dentro_de_otra_palabra_no_es_una_decision():
    assert v.ID_D.findall("PED-1001 y D-03.") == ["D-03"]
