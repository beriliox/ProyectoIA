"""Etapas 1 y 2 de la carga de PDF: lectura y chunks. No usa la clave ni gasta cuota."""

import pytest

from api.orientador.servicio import documentos_pdf as pdf

RUTA = pdf.DOCS / "bono_30.pdf"


def test_lee_una_pagina_por_documento_con_su_fuente():
    paginas = pdf.leer_pdf(RUTA)
    assert [p.metadata["pagina"] for p in paginas] == [1, 2]
    assert paginas[0].metadata["fuente"] == "bono_30.pdf, p. 1"
    assert "$30.000" in paginas[0].page_content
    assert "9 meses" in paginas[1].page_content


def test_normaliza_espacios_duros_y_parentesis_sueltos():
    texto = pdf.leer_pdf(RUTA)[1].page_content
    assert "\xa0" not in texto
    assert "Ley N° 20.255)" in texto


def test_une_las_lineas_de_un_mismo_parrafo_y_separa_los_titulos():
    texto = pdf.leer_pdf(RUTA)[0].page_content
    assert "tienes hijos o hijas entre 0 y 13 años" in texto  # linea cortada por el renglon del PDF
    assert "Bono $30 mil por hijo\nÚltima actualización" in texto  # un titulo no se une al siguiente


def test_un_pdf_que_no_existe_falla_con_su_nombre():
    with pytest.raises(FileNotFoundError, match="no_existe.pdf"):
        pdf.leer_pdf(pdf.DOCS / "no_existe.pdf")


def test_los_chunks_caben_no_estan_vacios_y_conservan_la_fuente():
    chunks = pdf.trocear(pdf.leer_pdf(RUTA))
    assert len(chunks) > 2
    for c in chunks:
        assert c.page_content.strip()
        assert len(c.page_content) <= pdf.CHUNK_SIZE
        assert c.metadata["fuente"].startswith("bono_30.pdf, p. ")


def test_los_chunks_se_numeran_por_pagina_desde_uno():
    chunks = pdf.trocear(pdf.leer_pdf(RUTA))
    for pagina in (1, 2):
        numeros = [c.metadata["chunk"] for c in chunks if c.metadata["pagina"] == pagina]
        assert numeros == list(range(1, len(numeros) + 1))


def test_ningun_dato_clave_queda_partido_entre_chunks_sin_el():
    # un plazo o un monto debe aparecer completo en algun chunk (si no, la recuperacion no lo encontraria)
    todo = " ".join(c.page_content for c in pdf.trocear(pdf.leer_pdf(RUTA)))
    for dato in ("$30.000", "9 meses", "15 meses", "no debes postular"):
        assert dato.lower() in todo.lower()
