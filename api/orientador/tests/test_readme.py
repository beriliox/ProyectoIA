"""El verificador del README (Bloque 44): sin red."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # los scripts se ejecutan desde api/orientador

import verificar_readme as v  # noqa: E402

BASE = "# P\n" + "".join(f"## {t}\nx\n" for t in v.SECCIONES.values())


def test_dice_que_seccion_falta():
    assert v.secciones_presentes(BASE)[0]
    ok, evidencia = v.secciones_presentes(BASE.replace("## Decisiones\nx\n", ""))
    assert not ok and "Decisiones" in evidencia


def test_un_comentario_en_un_bloque_de_codigo_no_es_un_titulo():
    assert list(v.secciones("## Pruebas\n```bash\n# 1. construir\n```\n")) == ["pruebas"]


def test_rutas_y_comandos_inexistentes_se_nombran_y_no_pasan_en_vacio():
    assert "docs/no_existe.md" in v.rutas_validas("Mira `docs/no_existe.md`.")[1]
    assert "no_existe.py" in v.comandos_validos("```\npython no_existe.py\n```")[1]
    assert not v.rutas_validas("Nada.")[0] and not v.comandos_validos("Nada.")[0]


def test_un_secreto_en_el_readme_se_detecta():
    assert not v.sin_secretos("API_KEY=abcdefgh1234")[0]
