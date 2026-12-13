"""Carga del corpus .txt al indice del orientador (indice_orientador). Embeddings falsos: no usa la clave ni gasta cuota."""

import pytest

from api.orientador.servicio import documentos

RUTA = documentos.CORPUS / "fonasa.txt"


def test_la_carpeta_del_indice_y_la_coleccion_son_del_orientador():
    assert documentos.CARPETA_INDICE.name == "indice_orientador"
    assert documentos.COLECCION == "corpus_orientador"


def test_solo_se_indexan_los_txt_de_la_carpeta(tmp_path):
    for nombre in ("a.txt", "b.pdf", "notas.md"):
        (tmp_path / nombre).write_text("## 1. X\ny\n", encoding="utf-8")
    assert [a.name for a in documentos.archivos_indexables(tmp_path)] == ["a.txt"]


def test_un_txt_que_no_existe_falla_con_su_nombre():
    with pytest.raises(FileNotFoundError, match="no_existe.txt"):
        documentos.leer_chunks(documentos.CORPUS / "no_existe.txt")


# ---------- Indexar en Chroma con embeddings falsos (sin clave ni cuota)
from langchain_core.embeddings import DeterministicFakeEmbedding  # noqa: E402

FALSOS = DeterministicFakeEmbedding(size=32)


def test_indexa_cada_chunk_con_su_id_y_su_fuente(tmp_path):
    indice = documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    guardado = indice.get()
    assert len(guardado["ids"]) == len(documentos.leer_chunks(RUTA))
    assert "fonasa.txt:p1:c1" in guardado["ids"]
    assert all(m["fuente"].startswith("fonasa.txt, sección ") for m in guardado["metadatas"])


def test_indexar_dos_veces_no_duplica(tmp_path):
    documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    indice = documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    assert indice._collection.count() == len(documentos.leer_chunks(RUTA))


def test_reindexar_borra_los_chunks_que_ya_no_existen(tmp_path, monkeypatch):
    documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    todos = documentos.leer_chunks(RUTA)
    monkeypatch.setattr(documentos, "leer_chunks", lambda ruta: todos[:2])  # el .txt "ahora" tiene solo 2 secciones
    indice = documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    assert indice._collection.count() == 2


def test_el_indice_persiste_y_se_abre_sin_reindexar(tmp_path):
    documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    abierto = documentos.abrir_indice(tmp_path, FALSOS)
    assert abierto._collection.count() == len(documentos.leer_chunks(RUTA))


# ---------- Recuperacion
def test_recuperar_devuelve_k_chunks_con_distancia_y_fuente(tmp_path):
    indice = documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    resultado = documentos.recuperar("en que tramo de fonasa estoy", indice, k=3)
    assert len(resultado) == 3
    distancias = [d for _, d in resultado]
    assert distancias == sorted(distancias)  # el mas parecido primero
    assert all(c.metadata["fuente"].startswith("fonasa.txt, sección ") for c, _ in resultado)


def test_recuperar_con_la_pregunta_igual_al_chunk_lo_trae_primero(tmp_path):
    indice = documentos.indexar_documento(RUTA, tmp_path, FALSOS)
    chunk = documentos.leer_chunks(RUTA)[3]
    primero, distancia = documentos.recuperar(chunk.page_content, indice, k=1)[0]
    assert primero.metadata["fuente"] == chunk.metadata["fuente"]
    assert distancia < 1e-6


def test_ningun_chunk_del_corpus_activa_el_filtro_de_inyeccion():
    from api.orientador.servicio import rag_orientador
    for c in (c for a in documentos.archivos_indexables(documentos.CORPUS) for c in documentos.leer_chunks(a)):
        assert not rag_orientador.detectar_inyeccion(c.page_content), c.metadata["fuente"]


def test_el_corpus_txt_da_un_chunk_por_seccion_con_su_fuente(tmp_path):
    ruta = tmp_path / "tema.txt"
    ruta.write_text("# TEMA: Prueba\n\n## 1. Bono A\nFUENTE: https://a.cl/x ; https://b.cl\nMONTO: 1\n\n"
                    "## 7. Bono B\nFUENTE: doc.pdf (https://c.cl/y.pdf)\n", encoding="utf-8")
    a, b = documentos.leer_chunks(ruta)
    assert a.metadata["fuente"] == "tema.txt, sección 1. Bono A"
    assert b.metadata["fuente"] == "tema.txt, sección 7. Bono B"
    assert a.page_content.startswith("TEMA: Prueba\n## Bono A\n") and "Bono B" not in a.page_content
    assert documentos.id_chunk(b.metadata) == "tema.txt:p2:c1"


def test_si_el_embedding_falla_el_indice_anterior_se_conserva(tmp_path):
    class SinCuota(type(FALSOS)):
        def embed_documents(self, textos):
            raise RuntimeError("429")

    antes = sorted(documentos.indexar_documento(RUTA, tmp_path, FALSOS).get()["ids"])
    with pytest.raises(RuntimeError):
        documentos.indexar_documento(RUTA, tmp_path, SinCuota(size=32))
    assert sorted(documentos.abrir_indice(tmp_path, FALSOS).get()["ids"]) == antes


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
    documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    (corpus / "b.txt").rename(corpus / "c.txt")  # renombrado: b queda huerfano
    indice, huerfanos = documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert huerfanos == ["b.txt"] and origenes(indice) == ["a.txt", "c.txt"]


def test_indexar_una_carpeta_no_borra_los_documentos_de_otra(tmp_path):
    documentos.indexar_carpeta(corpus_de_prueba(tmp_path / "otra", "z.txt"), tmp_path / "indice", FALSOS)
    corpus = corpus_de_prueba(tmp_path / "corpus", "a.txt")
    indice, huerfanos = documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert huerfanos == [] and origenes(indice) == ["a.txt", "z.txt"]


def test_una_carpeta_vacia_no_vacia_el_indice(tmp_path):
    corpus = corpus_de_prueba(tmp_path / "corpus", "a.txt")
    documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    (corpus / "a.txt").unlink()
    with pytest.raises(ValueError):
        documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert origenes(documentos.abrir_indice(tmp_path / "indice", FALSOS)) == ["a.txt"]


def test_si_un_embedding_falla_no_se_borran_los_huerfanos(tmp_path, monkeypatch):
    corpus = corpus_de_prueba(tmp_path / "corpus", "a.txt", "b.txt")
    documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    (corpus / "b.txt").unlink()
    monkeypatch.setattr(documentos, "indexar_documento", lambda *a: (_ for _ in ()).throw(RuntimeError("429")))
    with pytest.raises(RuntimeError):
        documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    assert origenes(documentos.abrir_indice(tmp_path / "indice", FALSOS)) == ["a.txt", "b.txt"]


def test_buscar_fuente_solo_lee_secciones_del_corpus():
    from api.orientador.servicio.documentos import buscar_fuente

    assert buscar_fuente("fonasa.txt", 1)["fuente"].startswith("fonasa.txt, sección 1. ")
    assert buscar_fuente("fonasa.txt", 999) is None
    assert buscar_fuente("../requirements.txt", 1) is None  # nada fuera de la carpeta del corpus
