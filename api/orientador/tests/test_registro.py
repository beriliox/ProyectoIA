"""Registro de ejecucion (Bloque 41): sin Docker ni llamadas al modelo."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # los scripts se ejecutan desde api/orientador

import buscar_secretos  # noqa: E402
import registrar_ejecucion as registro  # noqa: E402
import verificar_registro as verificador  # noqa: E402


def test_regenerar_reemplaza_solo_la_zona_automatica():
    primero = registro.armar("zona 1", "")
    escrito = primero.replace("[COMPLETAR] Lo que viste", "Nota escrita a mano")
    segundo = registro.armar("zona 2", escrito)
    assert "zona 2" in segundo and "zona 1" not in segundo
    assert "Nota escrita a mano" in segundo


def test_el_verificador_detecta_un_registro_sin_completar_o_editado_a_mano():
    texto = registro.armar("- Escenarios: 2 de 2 cumplidos\n- Pruebas automáticas: 1 pasan, 0 fallan.\n"
                           "| E-01 | tramite | pasa |\n| E-02 | tramite | no cita |", "")
    assert verificador.estructura(texto)[0]
    assert not verificador.manual_completo(texto)[0]
    assert "la tabla suma 1 de 2" in verificador.cifras_coherentes(texto)[1]


def test_reconoce_claves_de_los_dos_formatos_y_asignaciones():
    for secreto in ("AIza" + "a" * 35, "AQ." + "b" * 40, "API_KEY=abc123", "POSTGRES_PASSWORD: hola"):
        assert buscar_secretos.con_forma_de_secreto(secreto), secreto
    assert not buscar_secretos.con_forma_de_secreto("La variable API_KEY se define en .env")
