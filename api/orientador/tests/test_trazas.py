"""Trazas: un evento por etapa, en memoria y en un archivo JSONL. Sin clave ni cuota."""

import json

from api.orientador.servicio import trazas


def test_cada_evento_queda_en_memoria_y_en_el_archivo(tmp_path):
    archivo = tmp_path / "t.jsonl"
    t = trazas.Traza(archivo)
    t.evento("a", x=1)
    t.evento("b", x=2)
    lineas = [json.loads(linea) for linea in archivo.read_text(encoding="utf-8").splitlines()]
    assert [e["evento"] for e in lineas] == ["a", "b"] == [e["evento"] for e in t.eventos]
    assert {e["trace_id"] for e in lineas} == {t.trace_id}
    assert lineas[0]["ms"] <= lineas[1]["ms"]


def test_una_falla_al_escribir_no_rompe_la_consulta(tmp_path):
    t = trazas.Traza(tmp_path)  # una carpeta no se puede abrir como archivo
    t.evento("a")
    assert len(t.eventos) == 1


def test_el_texto_solo_se_guarda_si_se_pide(tmp_path):
    assert trazas.Traza(tmp_path / "a", contenido=False).contenido(pregunta="hola") == {}
    assert trazas.Traza(tmp_path / "b", contenido=True).contenido(pregunta="hola") == {"pregunta": "hola"}


def test_leer_agrupa_por_consulta_y_salta_lineas_cortadas(tmp_path):
    archivo = tmp_path / "t.jsonl"
    for _ in range(2):
        t = trazas.Traza(archivo)
        t.evento("consulta_recibida")
        t.evento("consulta_terminada", estado="ok", latencia_total_ms=10)
    with archivo.open("a", encoding="utf-8") as f:
        f.write('{"trace_id": "cortada"\n')
    eventos = trazas.leer(archivo)
    assert len(trazas.agrupar(eventos)) == 2
    assert trazas.resumen(eventos)["estados"] == {"ok": 2}


def test_leer_un_archivo_que_no_existe_devuelve_vacio(tmp_path):
    assert trazas.leer(tmp_path / "no_existe.jsonl") == []
