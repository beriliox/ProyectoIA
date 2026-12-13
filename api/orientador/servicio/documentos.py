"""Carga del corpus (.txt) a la base vectorial del orientador: leer cada seccion como un chunk, calcular sus
embeddings y guardarlos en Chroma (indice_orientador/). Leer y partir no usan la API ni tienen costo."""

import re
import sys
from pathlib import Path

from langchain_core.documents import Document

CORPUS = Path(__file__).resolve().parents[1] / "corpus"  # los .txt de la carpeta, sin entrar en subcarpetas


# Corpus .txt: cada seccion "## " es un chunk entero, asi un requisito no queda separado del nombre de su beneficio.
# La cita dice donde leerla en el corpus: archivo, numero y titulo de la seccion (no la URL de su linea FUENTE).
def leer_txt(ruta):
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FileNotFoundError(f"No existe el documento: {ruta}")
    cabecera, *secciones = re.split(r"^## ", ruta.read_text(encoding="utf-8-sig"), flags=re.MULTILINE)
    tema = re.search(r"^# TEMA: *(.+)$", cabecera, re.MULTILINE)
    tema = tema[1].strip() if tema else ruta.stem
    documentos = []
    for numero, seccion in enumerate(secciones, 1):
        titulo, _, cuerpo = seccion.partition("\n")
        escrito, titulo = re.match(r"(?:(\d+)\.)?\s*(.*)", titulo.strip()).groups()  # se cita el numero escrito en el .txt
        documentos.append(Document(page_content=f"TEMA: {tema}\n## {titulo}\n{cuerpo.strip()}", metadata={
            "fuente": f"{ruta.name}, sección {escrito or numero}. {titulo}", "origen": ruta.name, "pagina": numero, "chunk": 1}))
    return documentos


# La seccion que cita una respuesta, o None. No usa el modelo ni el indice
def buscar_fuente(archivo, numero, corpus=CORPUS):
    ruta = Path(corpus) / Path(archivo).name  # solo archivos de la carpeta del corpus
    for documento in leer_txt(ruta) if ruta.is_file() else []:
        if documento.metadata["fuente"].startswith(f"{ruta.name}, sección {numero}. "):
            return {"fuente": documento.metadata["fuente"], "texto": documento.page_content}
    return None


def leer_chunks(ruta):
    return leer_txt(ruta)


# ---------- Embeddings y base vectorial (Chroma)
# Indice aparte de indice_gate2 (el del Gate 2): un error aqui no lo contamina
CARPETA_INDICE = Path(__file__).resolve().parents[1] / "indice_orientador"
COLECCION = "corpus_orientador"


# Se importa aqui y no arriba: asi leer el corpus no exige la clave, y rag_orientador copia API_KEY a GOOGLE_API_KEY al importarse
def embeddings_gemini():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    from . import rag_orientador

    from google import genai
    from google.genai.types import HttpOptions, HttpRetryOptions

    embeddings = GoogleGenerativeAIEmbeddings(model=rag_orientador.MODELO_EMBEDDINGS)
    # ponytail: la clase no expone timeout ni reintentos (request_options y client_args no llegan a la peticion),
    # asi que se reemplaza su cliente del SDK; la clave sale de GOOGLE_API_KEY. Quitarlo cuando la clase los acepte.
    # Indexar un archivo grande manda muchos textos por llamada: si corta, sube TIMEOUT_MODELO solo para indexar.
    embeddings.client = genai.Client(http_options=HttpOptions(
        timeout=int(rag_orientador.TIMEOUT_MODELO * 1000), retry_options=HttpRetryOptions(attempts=rag_orientador.INTENTOS_MODELO)))
    return embeddings


def abrir_indice(carpeta=CARPETA_INDICE, embeddings=None):
    from langchain_chroma import Chroma

    return Chroma(persist_directory=str(carpeta), collection_name=COLECCION,
                  embedding_function=embeddings or embeddings_gemini())


def id_chunk(metadatos):
    return f"{metadatos['origen']}:p{metadatos['pagina']}:c{metadatos['chunk']}"


# Id estable por seccion ("fonasa.txt:p1:c1": archivo, numero de seccion, chunk): reindexar actualiza, no duplica.
# Lo que sobra se borra al final: si el embedding falla (cuota), el indice anterior queda intacto.
def indexar_documento(ruta, carpeta=CARPETA_INDICE, embeddings=None):
    chunks = leer_chunks(ruta)
    if not chunks:
        raise ValueError(f"El documento no tiene texto para indexar: {ruta}")
    for c in chunks:  # la carpeta de origen permite borrar despues los documentos que ya no estan en ella
        c.metadata["carpeta"] = Path(ruta).resolve().parent.name
    indice = abrir_indice(carpeta, embeddings)
    origen = chunks[0].metadata["origen"]
    viejos = indice.get(where={"origen": origen})["ids"]
    ids = [id_chunk(c.metadata) for c in chunks]
    indice.add_documents(chunks, ids=ids)  # mismo id: actualiza
    sobran = sorted(set(viejos) - set(ids))
    if sobran:
        indice.delete(ids=sobran)
    return indice


def archivos_indexables(carpeta_docs):
    return sorted(Path(carpeta_docs).glob("*.txt"))


# Indexa todos los .txt de una carpeta y borra del indice los documentos de esa misma carpeta que ya no
# estan (quitados o renombrados). Solo toca los chunks marcados con esa carpeta: indexar otra carpeta no borra corpus/.
# Se borra al final: si un embedding falla a mitad de camino, no se pierde nada. Devuelve (indice, huerfanos).
# ponytail: los chunks indexados antes de este cambio no tienen "carpeta" y no se borran: reindexa cada carpeta una vez.
def indexar_carpeta(carpeta_docs, carpeta=CARPETA_INDICE, embeddings=None, al_indexar=None):
    archivos = archivos_indexables(carpeta_docs)
    if not archivos:  # una carpeta vacia (o un error al copiarla) no debe vaciar el indice
        raise ValueError(f"No hay .txt para indexar en {carpeta_docs}")
    indice = None
    for archivo in archivos:
        indice = indexar_documento(archivo, carpeta, embeddings)
        if al_indexar:
            al_indexar(archivo, indice)
    presentes = {a.name for a in archivos}
    guardados = indice.get(where={"carpeta": Path(carpeta_docs).resolve().name}, include=["metadatas"])
    huerfanos = sorted({m["origen"] for m in guardados["metadatas"]} - presentes)
    sobran = [i for i, m in zip(guardados["ids"], guardados["metadatas"]) if m["origen"] in huerfanos]
    if sobran:
        indice.delete(ids=sobran)
    return indice, huerfanos


# ---------- Recuperacion (sin LLM). Chroma devuelve distancia: menor = mas parecido
def recuperar(pregunta, indice, k=3):
    return indice.similarity_search_with_score(pregunta, k=k)


# ---------- RAG con traza (servicio/rag_orientador.py y servicio/trazas.py)
def preguntar(pregunta, indice=None, modelo=None, k=None):
    from . import rag_orientador

    return rag_orientador.responder(pregunta, indice or abrir_indice(), modelo, k or rag_orientador.K)


def main(argumentos):
    comando = argumentos[0] if argumentos else "chunks"
    if comando == "preguntar":  # python -m ...documentos preguntar "pregunta" [carpeta]  (embedding + generacion)
        carpeta = Path(argumentos[2]) if len(argumentos) > 2 else CARPETA_INDICE
        from . import trazas

        resultado = preguntar(argumentos[1], abrir_indice(carpeta))
        print(resultado.completa())
        trazas.mostrar(resultado.eventos)  # el flujo de esta consulta: recuperacion, filtro, generacion y respuesta
        return 0
    if comando == "consultar":  # python -m ...documentos consultar "pregunta" [carpeta]  (1 embedding por consulta)
        carpeta = Path(argumentos[2]) if len(argumentos) > 2 else CARPETA_INDICE
        for chunk, distancia in recuperar(argumentos[1], abrir_indice(carpeta)):
            print(f"\n[{distancia:.3f}] {chunk.metadata['fuente']} chunk {chunk.metadata['chunk']}\n{chunk.page_content[:160]}...")
        return 0
    if comando == "indexar":  # python -m ...documentos indexar [archivo o carpeta] [carpeta_indice]  (gasta embeddings)
        ruta = Path(argumentos[1]) if len(argumentos) > 1 else CORPUS
        carpeta = Path(argumentos[2]) if len(argumentos) > 2 else CARPETA_INDICE
        def informar(archivo, indice):
            print(f"{archivo.name}: indexado ({indice._collection.count()} chunks en total en {carpeta})")

        if not ruta.is_dir():
            informar(ruta, indexar_documento(ruta, carpeta))
            return 0
        indice, huerfanos = indexar_carpeta(ruta, carpeta, al_indexar=informar)
        for origen in huerfanos:
            print(f"{origen}: ya no esta en {ruta.name}/, se borraron sus chunks")
        print(f"Total: {indice._collection.count()} chunks en {carpeta}")
        return 0
    ruta = Path(argumentos[1]) if len(argumentos) > 1 else CORPUS / "rsh.txt"
    chunks = leer_chunks(ruta)
    print(f"{ruta.name}: {len(chunks)} chunks")
    for c in chunks:
        print(f"\n--- {c.metadata['fuente']} chunk {c.metadata['chunk']} ({len(c.page_content)} caracteres)\n{c.page_content}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
