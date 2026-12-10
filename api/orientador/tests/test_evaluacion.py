"""Evaluacion de la recuperacion con embeddings falsos: sin clave ni cuota.
Con DeterministicFakeEmbedding, una pregunta igual al texto de un chunk queda a distancia 0 y cualquier otra, lejos."""

from langchain_core.embeddings import DeterministicFakeEmbedding

from api.orientador.servicio import documentos_pdf as pdf
from api.orientador.servicio import evaluacion

FALSOS = DeterministicFakeEmbedding(size=32)


def indice_de_prueba(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.txt").write_text("# TEMA: A\n\n## 1. Uno\nTexto uno.\n\n## 2. Dos\nTexto dos.\n", encoding="utf-8")
    indice, _ = pdf.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    return indice, {d.metadata["fuente"]: d.page_content for d in pdf.leer_chunks(corpus / "a.txt")}


def test_acierta_bloquea_y_resume(tmp_path):
    indice, textos = indice_de_prueba(tmp_path)
    casos = [(textos["a.txt, sección 2. Dos"], ["a.txt, sección 2."]),   # su propio texto: primer lugar
             (textos["a.txt, sección 1. Uno"], ["a.txt, sección 2."]),   # pasa otra seccion: no acierta
             ("algo totalmente ajeno", [])]                              # lejos de todo: bloqueada
    filas = evaluacion.evaluar(indice, casos, k=2, umbral=1.0)
    assert [f["ok"] for f in filas] == [True, False, True]
    assert filas[0]["rango"] == 1 and filas[2]["pasan"] == []
    assert evaluacion.resumen(filas) == {"aciertos": 0.5, "acierto_1": 0.5, "mrr": 0.5, "bloqueos": 1.0, "casos": 3}


def test_una_pregunta_ajena_que_pasa_el_umbral_es_un_fallo(tmp_path):
    indice, textos = indice_de_prueba(tmp_path)
    fila, = evaluacion.evaluar(indice, [("algo totalmente ajeno", [])], k=2, umbral=1e9)  # umbral que deja pasar todo
    assert not fila["ok"] and len(fila["pasan"]) == 2


def test_aprueba_solo_si_cumple_ambos_minimos():
    assert evaluacion.aprueba({"aciertos": 1.0, "bloqueos": evaluacion.MINIMO_BLOQUEOS})
    assert not evaluacion.aprueba({"aciertos": 0.5, "bloqueos": 1.0})
    assert not evaluacion.aprueba({"aciertos": 1.0, "bloqueos": 0.5})


def test_los_casos_apuntan_a_secciones_que_existen_en_el_corpus():
    fuentes = [d.metadata["fuente"] for a in pdf.archivos_indexables(pdf.CORPUS) for d in pdf.leer_chunks(a)]
    for pregunta, esperadas in evaluacion.CASOS:
        for esperada in esperadas:
            assert any(f.startswith(esperada) for f in fuentes), f"{esperada} no existe ({pregunta})"
