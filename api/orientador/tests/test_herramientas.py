"""Herramientas de calculo del agente. Sin clave ni cuota."""

import pytest

from api.orientador.servicio import documentos
from api.orientador.servicio import herramientas, rag_orientador


@pytest.mark.parametrize("ingreso, cargas, tramo", [
    (0, 0, "B"), (553_553, 0, "B"), (553_554, 0, "C"), (808_187, 0, "C"), (808_188, 0, "D"),
    (600_000, 2, "C"), (600_000, 3, "B"), (900_000, 3, "C"), (400_000, 5, "B"),
])
def test_tramo_segun_ingreso_y_cargas(ingreso, cargas, tramo):
    assert herramientas.tramo_fonasa(ingreso, cargas) == tramo


def test_las_reglas_siguen_siendo_las_del_corpus():
    tramos = next(d.page_content for d in documentos.leer_chunks(documentos.CORPUS / "fonasa.txt")
                  if d.metadata["fuente"].startswith("fonasa.txt, sección 1."))
    assert herramientas.pesos(herramientas.TOPE_B) in tramos and herramientas.pesos(herramientas.TOPE_C) in tramos
    assert f"con {herramientas.CARGAS_PARA_BAJAR} o más cargas" in tramos


def test_la_herramienta_explica_el_tramo_y_rechaza_datos_invalidos():
    texto = herramientas.calcular_tramo_fonasa.invoke({"ingreso_mensual": 600000})
    assert texto.startswith("Tramo C para un ingreso imponible mensual de $600.000 con 0 cargas")
    assert rag_orientador._ejecutar(herramientas.HERRAMIENTAS, {"name": "calcular_tramo_fonasa", "args": {"ingreso_mensual": -1}}
                             ).startswith("No se pudo calcular")
    assert rag_orientador._ejecutar(herramientas.HERRAMIENTAS, {"name": "otra", "args": {}}) == "Herramienta no disponible."


def test_ingreso_por_integrante_divide_y_valida():
    texto = herramientas.calcular_ingreso_por_integrante.invoke({"ingreso_hogar": 1_200_000, "integrantes": 4})
    assert texto.startswith("Ingreso por integrante: $300.000 al mes ($1.200.000 entre 4 integrantes)")
    sin_integrantes = {"name": "calcular_ingreso_por_integrante", "args": {"ingreso_hogar": 1000, "integrantes": 0}}
    assert rag_orientador._ejecutar(herramientas.HERRAMIENTAS, sin_integrantes).startswith("No se pudo calcular")


def test_el_indice_de_necesidades_reproduce_el_ejemplo_oficial():
    from api.orientador.servicio.herramientas import indice_necesidades

    assert round(indice_necesidades(3, [35, 38, 8]), 4) == 2.4577  # pagina 14: $1.100.000 -> $447.578
    assert int(1_100_000 / indice_necesidades(3, [35, 38, 8])) == 447_578
