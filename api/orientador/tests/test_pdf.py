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


# ---------- Etapa 3: indexar en Chroma con embeddings falsos (sin clave ni cuota)
from langchain_core.embeddings import DeterministicFakeEmbedding  # noqa: E402

FALSOS = DeterministicFakeEmbedding(size=32)


def test_indexa_cada_chunk_con_su_id_y_su_fuente(tmp_path):
    indice = pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    guardado = indice.get()
    assert len(guardado["ids"]) == len(pdf.trocear(pdf.leer_pdf(RUTA)))
    assert "bono_30.pdf:p1:c1" in guardado["ids"]
    assert all(m["fuente"].startswith("bono_30.pdf, p. ") for m in guardado["metadatas"])


def test_indexar_dos_veces_no_duplica(tmp_path):
    pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    indice = pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    assert indice._collection.count() == len(pdf.trocear(pdf.leer_pdf(RUTA)))


def test_reindexar_borra_los_chunks_que_ya_no_existen(tmp_path, monkeypatch):
    pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    todos = pdf.trocear(pdf.leer_pdf(RUTA))
    monkeypatch.setattr(pdf, "trocear", lambda paginas: todos[:2])  # el PDF "ahora" produce solo 2 chunks
    indice = pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    assert indice._collection.count() == 2


def test_el_indice_persiste_y_se_abre_sin_reindexar(tmp_path):
    pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    abierto = pdf.abrir_indice_pdf(tmp_path, FALSOS)
    assert abierto._collection.count() == len(pdf.trocear(pdf.leer_pdf(RUTA)))


# ---------- Etapa 4: recuperacion
def test_recuperar_devuelve_k_chunks_con_distancia_y_fuente(tmp_path):
    indice = pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    resultado = pdf.recuperar("cuanto plazo tengo para cobrar", indice, k=3)
    assert len(resultado) == 3
    distancias = [d for _, d in resultado]
    assert distancias == sorted(distancias)  # el mas parecido primero
    assert all(c.metadata["fuente"].startswith("bono_30.pdf, p. ") for c, _ in resultado)


def test_recuperar_con_la_pregunta_igual_al_chunk_lo_trae_primero(tmp_path):
    indice = pdf.indexar_documento(RUTA, tmp_path, FALSOS)
    chunk = pdf.trocear(pdf.leer_pdf(RUTA))[3]
    primero, distancia = pdf.recuperar(chunk.page_content, indice, k=1)[0]
    assert primero.metadata["chunk"] == chunk.metadata["chunk"] and primero.metadata["pagina"] == 2
    assert distancia < 1e-6


def test_ningun_chunk_del_pdf_activa_el_filtro_de_inyeccion():
    from api.orientador.servicio import rag_pdf
    for c in pdf.trocear(pdf.leer_pdf(RUTA)):
        assert not rag_pdf.detectar_inyeccion(c.page_content), c.metadata["fuente"]


def test_el_corpus_txt_da_un_chunk_por_seccion_con_su_fuente(tmp_path):
    ruta = tmp_path / "tema.txt"
    ruta.write_text("# TEMA: Prueba\n\n## 1. Bono A\nFUENTE: https://a.cl/x ; https://b.cl\nMONTO: 1\n\n"
                    "## 7. Bono B\nFUENTE: doc.pdf (https://c.cl/y.pdf)\n", encoding="utf-8")
    a, b = pdf.leer_chunks(ruta)
    assert a.metadata["fuente"] == "tema.txt, sección 1. Bono A"
    assert b.metadata["fuente"] == "tema.txt, sección 7. Bono B"
    assert a.page_content.startswith("TEMA: Prueba\n## Bono A\n") and "Bono B" not in a.page_content
    assert pdf.id_chunk(b.metadata) == "tema.txt:p2:c1"


def test_si_el_embedding_falla_el_indice_anterior_se_conserva(tmp_path):
    class SinCuota(type(FALSOS)):
        def embed_documents(self, textos):
            raise RuntimeError("429")

    antes = sorted(pdf.indexar_documento(RUTA, tmp_path, FALSOS).get()["ids"])
    with pytest.raises(RuntimeError):
        pdf.indexar_documento(RUTA, tmp_path, SinCuota(size=32))
    assert sorted(pdf.abrir_indice_pdf(tmp_path, FALSOS).get()["ids"]) == antes


# ---------- Documentos huerfanos: quitados o renombrados de la carpeta
def corpus_de_prueba(carpeta, *nombres):
    carpeta.mkdir(exist_ok=True)
    for nombre in nombres:
        (carpeta / nombre).write_text(f"# TEMA: {nombre}\n\n## 1. Seccion de {nombre}\nTexto de {nombre}.\n", encoding="utf-8")
    return carpeta


def origenes(indice):
    return sorted({m["origen"] for m in indice.get()["metadatas"]})


def test_indexar_una_carpeta_borra_los_documentos_que_ya_no_estan(tmp_path):
    corpus = corpus_de_prueba(tmp_path / "corpus", "a.txt", "b.txt")
    pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    (corpus / "b.txt").rename(corpus / "c.txt")  # renombrado: b queda huerfano
    indice, huerfanos = pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert huerfanos == ["b.txt"] and origenes(indice) == ["a.txt", "c.txt"]


def test_indexar_una_carpeta_no_borra_los_documentos_de_otra(tmp_path):
    pdf.indexar_documento(RUTA, tmp_path / "indice", FALSOS)  # docs/bono_30.pdf
    corpus = corpus_de_prueba(tmp_path / "corpus", "a.txt")
    indice, huerfanos = pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert huerfanos == [] and origenes(indice) == ["a.txt", "bono_30.pdf"]


def test_una_carpeta_vacia_no_vacia_el_indice(tmp_path):
    corpus = corpus_de_prueba(tmp_path / "corpus", "a.txt")
    pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    (corpus / "a.txt").unlink()
    with pytest.raises(ValueError):
        pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert origenes(pdf.abrir_indice_pdf(tmp_path / "indice", FALSOS)) == ["a.txt"]


def test_si_un_embedding_falla_no_se_borran_los_huerfanos(tmp_path, monkeypatch):
    corpus = corpus_de_prueba(tmp_path / "corpus", "a.txt", "b.txt")
    pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    (corpus / "b.txt").unlink()
    monkeypatch.setattr(pdf, "indexar_documento", lambda *a: (_ for _ in ()).throw(RuntimeError("429")))
    with pytest.raises(RuntimeError):
        pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert origenes(pdf.abrir_indice_pdf(tmp_path / "indice", FALSOS)) == ["a.txt", "b.txt"]
