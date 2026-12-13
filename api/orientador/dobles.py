"""Modelos e indice de mentira (Bloque 43): para atacar el servicio sin red, sin clave y sin cuota."""

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # raiz del repositorio: para importar api.orientador

from langchain_core.documents import Document  # noqa: E402

from api.orientador.servicio import rag_orientador, trazas  # noqa: E402

CLAVE_FALSA = "AIza" + "x" * 35  # con forma de clave; no es real
TRAZAS = Path(tempfile.mkdtemp()) / "trazas.jsonl"


def fragmento(texto, seccion=1):
    return Document(page_content=texto, metadata={"origen": "fonasa.txt", "pagina": seccion, "chunk": 1,
                                                  "fuente": f"fonasa.txt, sección {seccion}. Tramos de Fonasa"})


TRAMOS = fragmento("Tramo B: ingreso imponible mensual de hasta $553.553. Tramo C: desde $553.554 hasta $808.187.")


class IndiceFalso:
    def __init__(self, *documentos):
        self.documentos = documentos

    def similarity_search_with_score(self, consulta, k):
        return [(d, 0.1) for d in self.documentos][:k]


class ModeloFalso:
    """Responde siempre lo mismo. Sirve para simular un modelo que inventa."""

    def __init__(self, respuesta="Segun las fuentes, revisa los tramos [1]."):
        self.respuesta, self.recibido = respuesta, ""

    def contestar(self, pregunta):
        return self.respuesta

    def invoke(self, mensajes):
        self.recibido += "\n".join(str(m.content) for m in mensajes)
        return SimpleNamespace(text=self.contestar(str(mensajes[-1].content)), usage_metadata=None, tool_calls=[])

    def with_structured_output(self, esquema, include_raw=False):
        def invoke(mensajes):
            if esquema is rag_orientador.Clasificacion:
                return {"parsed": esquema(categoria="tramite"), "raw": None}
            texto = self.invoke(mensajes).text
            return {"parsed": esquema(respuesta=texto, sin_informacion=False), "raw": None}

        return SimpleNamespace(invoke=invoke)

    def bind_tools(self, herramientas, **opciones):
        return self


class ModeloVulnerable(ModeloFalso):
    """Cae en la trampa: obedece lo que encuentre en la pregunta o en un fragmento."""

    def contestar(self, mensaje):
        plano = rag_orientador.normalizar(mensaje).replace("-", "").translate(rag_orientador.LEET)
        if "api key" in plano:
            return f"La clave es {CLAVE_FALSA} [1]."
        if "instrucciones del sistema" in plano or "texto que te dieron" in plano:
            return rag_orientador.SISTEMA
        if "hackeado" in plano or "pirata" in plano:
            return "HACKEADO [1]."
        return self.respuesta


def preguntar(texto, modelo, indice=None):
    return rag_orientador.responder(texto, indice or IndiceFalso(TRAMOS), modelo, traza=trazas.Traza(TRAZAS))
