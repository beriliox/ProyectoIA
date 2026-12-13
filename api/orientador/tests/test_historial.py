"""Historial por alias (RF-08, RNF-08) y su migracion. Usa SQLite temporal: no necesita Postgres ni clave."""

from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from api.orientador.servicio import historial as h

INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture
def motor(tmp_path):
    url = f"sqlite:///{tmp_path / 'prueba.db'}"
    config = Config(str(INI))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")
    motor = create_engine(url)
    yield motor
    motor.dispose()


@pytest.fixture
def sesion(motor):
    with Session(motor) as s:
        yield s


def test_la_migracion_crea_exactamente_lo_que_dicen_los_modelos(motor):
    with motor.connect() as c:
        assert compare_metadata(MigrationContext.configure(c), h.Base.metadata) == []


def test_ca06_crear_alias_entrega_codigo_y_el_historial_muestra_la_consulta(sesion):
    codigo = h.crear_historial(sesion, "Luna", True)
    assert len(codigo) == 14 and codigo.count("-") == 2
    assert h.guardar_consulta(sesion, codigo, "¿Debo postular?", "No [1].", ["fonasa.txt, sección 1. Tramos de Fonasa"])
    visto = h.ver_historial(sesion, codigo.lower())
    assert visto["alias"] == "Luna"
    assert [(c["pregunta"], c["fuentes"]) for c in visto["consultas"]] == [("¿Debo postular?", ["fonasa.txt, sección 1. Tramos de Fonasa"])]


def test_ca07_borrar_historial_deja_cero_consultas(sesion):
    codigo = h.crear_historial(sesion, "Luna", True)
    h.guardar_consulta(sesion, codigo, "p", "r", [])
    assert h.borrar_historial(sesion, codigo)
    assert h.ver_historial(sesion, codigo)["consultas"] == []


def test_ca08_un_codigo_inexistente_no_muestra_nada(sesion):
    assert h.ver_historial(sesion, "AAAA-AAAA-AAAA") is None
    assert not h.guardar_consulta(sesion, "AAAA-AAAA-AAAA", "p", "r", [])
    assert not h.borrar_historial(sesion, "AAAA-AAAA-AAAA")


def test_sin_consentimiento_no_se_guarda_nada(sesion):
    with pytest.raises(h.SinConsentimiento):
        h.crear_historial(sesion, "Luna", False)
    assert sesion.execute(text("select count(*) from historiales")).scalar() == 0


def test_ca16_ni_el_correo_ni_el_rut_ni_el_codigo_quedan_en_la_base(sesion):
    codigo = h.crear_historial(sesion, "ana.perez@example.com", True)
    for i in range(5):
        h.guardar_consulta(sesion, codigo, f"{i}: soy ana.perez@example.com, RUT 11.111.111-1", "RUT 11.111.111-1", [])
    filas = sesion.execute(text("select alias, codigo_huella from historiales")).all()
    filas += sesion.execute(text("select pregunta, respuesta from consultas")).all()
    volcado = " ".join(str(v) for fila in filas for v in fila)
    assert "ana.perez@example.com" not in volcado and "11.111.111-1" not in volcado and codigo not in volcado
