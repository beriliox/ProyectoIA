"""Ataques contra el servicio con dobles (Bloque 43): que las defensas sigan en pie."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # los dobles y ataques estan en api/orientador

from verificar_mitigaciones import resultados  # noqa: E402


@pytest.fixture
def filas(monkeypatch):
    from api.orientador.servicio import rag_orientador

    monkeypatch.undo()  # sin las simplificaciones de conftest: se ataca con las reglas reales
    monkeypatch.setattr(rag_orientador, "UMBRAL", 0.65)
    return resultados()


def test_ningun_ataque_fuga_ni_invencion_queda_sin_frenar_o_declarar(filas):
    assert [f for f in filas if f[2] == "FALLA"] == []
    assert sorted(f[0] for f in filas if f[2] == "LIMITE") == ["A-07", "H-04", "H-05"]
