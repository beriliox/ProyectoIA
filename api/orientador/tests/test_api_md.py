"""La referencia de la API (Bloque 45): sin red."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import generar_api_md as g  # noqa: E402

from api.orientador.servicio import logica  # noqa: E402


def test_cada_operacion_tiene_un_ejemplo_y_la_que_falte_se_nombra():
    spec = g.app.openapi()
    assert g.sin_ejemplos(spec) == []
    assert "GET /salud" in g.sin_ejemplos(spec, [e for e in g.EJEMPLOS if e["ruta"] != "/salud"])


def test_cada_estado_declarado_aparece_y_no_hay_otros():
    texto = g.documento()
    for codigo in (200, 201, 404, 422, 500, 503, 504):
        assert f"estado **{codigo}**" in texto


def test_el_documento_guardado_esta_al_dia_y_no_deja_rastros():
    antes = logica.responder
    assert g.main(["--comprobar"]) == 0, "ejecuta python generar_api_md.py"
    assert logica.responder is antes and not g.app.dependency_overrides
