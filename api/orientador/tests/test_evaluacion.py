"""Evaluacion de la recuperacion con embeddings falsos: sin clave ni cuota.
Con DeterministicFakeEmbedding, una pregunta igual al texto de un chunk queda a distancia 0 y cualquier otra, lejos."""

from langchain_core.embeddings import DeterministicFakeEmbedding

from api.orientador.servicio import documentos
from api.orientador.servicio import evaluacion, rag_orientador

FALSOS = DeterministicFakeEmbedding(size=32)


def indice_de_prueba(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.txt").write_text("# TEMA: A\n\n## 1. Uno\nTexto uno.\n\n## 2. Dos\nTexto dos.\n", encoding="utf-8")
    indice, _ = documentos.indexar_carpeta(corpus, tmp_path / "indice", FALSOS)
    return indice, {d.metadata["fuente"]: d.page_content for d in documentos.leer_chunks(corpus / "a.txt")}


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
    fuentes = [d.metadata["fuente"] for a in documentos.archivos_indexables(documentos.CORPUS) for d in documentos.leer_chunks(a)]
    for pregunta, esperadas in evaluacion.CASOS:
        for esperada in esperadas:
            assert any(f.startswith(esperada) for f in fuentes), f"{esperada} no existe ({pregunta})"


# ---------- Clasificacion y agente: se reemplaza responder() por resultados fijos
def resultado(ruta, respuesta, fuentes=()):
    return rag_orientador.Resultado(respuesta, list(fuentes), "ok", "trace-x", [{"evento": "clasificacion", "categoria": ruta}])


def test_evaluar_rutas_mide_ruta_consistencia_dato_y_citas(monkeypatch):
    salidas = iter([resultado("calculo", "Quedas en el Tramo B [1].", [(1, "fonasa.txt, sección 1.")]),
                    resultado("tramite", "Quedas en el tramo C."),          # ruta y dato errados
                    resultado("fuera_de_tema", "Solo puedo orientarte..."),
                    resultado("fuera_de_tema", "Solo puedo orientarte...")])
    monkeypatch.setattr(rag_orientador, "responder", lambda *a, **k: next(salidas))
    casos = [("Gano 500 mil", "calculo", ["Tramo B"], None), ("¿Mundial?", "fuera_de_tema", [], None)]
    totales = evaluacion.resumen_rutas(evaluacion.evaluar_rutas(None, casos, repeticiones=2, modelo=object()))
    assert totales == {"rutas": 0.75, "consistencia": 0.5, "datos": 0.5, "citas": 0.5, "errores": 0, "corridas": 4}


def test_un_fallo_que_persiste_tras_los_reintentos_se_cuenta_aparte(monkeypatch):
    def falla(*a, **k):
        raise rag_orientador.ModeloNoDisponible("saturado")
    monkeypatch.setattr(rag_orientador, "responder", falla)
    esperas = []
    filas = evaluacion.evaluar_rutas(None, [("x", "tramite", [], None)], 2, object(), esperar=esperas.append)
    totales = evaluacion.resumen_rutas(filas)
    assert totales["errores"] == 2 and totales["corridas"] == 0 and totales["rutas"] is None
    assert len(esperas) == 2 * (evaluacion.INTENTOS_CUOTA - 1)  # espera antes de cada reintento
    assert not evaluacion.aprueba_rutas(totales)  # sin corridas validas no se aprueba


def test_una_cuota_agotada_se_espera_y_la_corrida_se_repite(monkeypatch):
    llamadas = []

    def una_vez_saturado(*a, **k):
        llamadas.append(1)
        if len(llamadas) == 1:
            raise rag_orientador.ModeloNoDisponible("saturado")
        return resultado("tramite", "ok")

    monkeypatch.setattr(rag_orientador, "responder", una_vez_saturado)
    esperas = []
    filas = evaluacion.evaluar_rutas(None, [("x", "tramite", [], None)], 1, object(), esperar=esperas.append)
    assert esperas == [evaluacion.ESPERA_CUOTA] and filas[0]["corridas"][0]["ruta"] == "tramite"


def test_un_dato_con_variantes_acepta_cualquiera(monkeypatch):
    monkeypatch.setattr(rag_orientador, "responder", lambda *a, **k: resultado("tramite", "Reclama en Supersalud [1].", [(1, "x")]))
    filas = evaluacion.evaluar_rutas(None, [("x", "reclamo", ["fonasa.cl|supersalud"], None)], 1, object())
    assert filas[0]["corridas"][0]["dato"] is True
