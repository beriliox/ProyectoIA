"""Carga de documentos (corpus .txt y PDF) a la base vectorial. Etapas 1 y 2: leer y partir en chunks (sin API ni costo)."""

import re
import sys
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

DOCS = Path(__file__).resolve().parents[1] / "docs"
CORPUS = Path(__file__).resolve().parents[1] / "corpus"  # los .txt de la carpeta, sin entrar en subcarpetas
CHUNK_SIZE = 600  # los requisitos y plazos del PDF son listas cortas: 200 los partiria a la mitad
CHUNK_OVERLAP = 80


# pypdf deja espacios duros (\xa0) y parentesis de cierre solos en una linea ("Ley N° 20.255\n)")
def normalizar(texto):
    texto = texto.replace("\xa0", " ")
    texto = re.sub(r"\s+\)", ")", texto)
    # El PDF parte los parrafos en cada linea del renglon: una linea que no termina en puntuacion y sigue
    # con minuscula es continuacion. Sin esto el splitter corta las frases a la mitad.
    texto = re.sub(r"(?<![.:;?!)])\n(?=[a-záéíóúñ])", " ", texto)
    return re.sub(r"[ \t]+", " ", texto).strip()


# Un Document por pagina. "fuente" es obligatoria: rag_pdf.responder la lee para citar [n]
def leer_pdf(ruta):
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FileNotFoundError(f"No existe el PDF: {ruta}")
    paginas = []
    for numero, pagina in enumerate(PdfReader(ruta).pages, 1):
        texto = normalizar(pagina.extract_text() or "")
        if texto:  # una pagina escaneada (sin texto) no aporta nada y no debe llegar al embedding
            paginas.append(Document(page_content=texto, metadata={
                "fuente": f"{ruta.name}, p. {numero}", "origen": ruta.name, "pagina": numero}))
    return paginas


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


def leer_chunks(ruta):
    return leer_txt(ruta) if Path(ruta).suffix == ".txt" else trocear(leer_pdf(ruta))


def trocear(paginas, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
    divisor = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks, contador = divisor.split_documents(paginas), {}
    for c in chunks:  # numera los chunks dentro de cada pagina: sera parte del id estable de la etapa 3
        pagina = c.metadata["pagina"]
        contador[pagina] = contador.get(pagina, 0) + 1
        c.metadata["chunk"] = contador[pagina]
    return chunks


# ---------- Etapa 3: embeddings y base vectorial (Chroma)
# Indice aparte de indice_gate2 (el del Gate 2): un error aqui no lo contamina
CARPETA_INDICE = Path(__file__).resolve().parents[1] / "indice_pdf"
COLECCION_PDF = "documentos_pdf"


# Se importa aqui y no arriba: asi leer y trocear no exigen la clave, y rag_pdf copia API_KEY a GOOGLE_API_KEY al importarse
def embeddings_gemini():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    from . import rag_pdf

    from google import genai
    from google.genai.types import HttpOptions, HttpRetryOptions

    embeddings = GoogleGenerativeAIEmbeddings(model=rag_pdf.MODELO_EMBEDDINGS)
    # ponytail: la clase no expone timeout ni reintentos (request_options y client_args no llegan a la peticion),
    # asi que se reemplaza su cliente del SDK; la clave sale de GOOGLE_API_KEY. Quitarlo cuando la clase los acepte.
    # Indexar un PDF grande manda muchos textos por llamada: si corta, sube TIMEOUT_MODELO solo para indexar.
    embeddings.client = genai.Client(http_options=HttpOptions(
        timeout=int(rag_pdf.TIMEOUT_MODELO * 1000), retry_options=HttpRetryOptions(attempts=rag_pdf.INTENTOS_MODELO)))
    return embeddings


def abrir_indice_pdf(carpeta=CARPETA_INDICE, embeddings=None):
    from langchain_chroma import Chroma

    return Chroma(persist_directory=str(carpeta), collection_name=COLECCION_PDF,
                  embedding_function=embeddings or embeddings_gemini())


def id_chunk(metadatos):
    return f"{metadatos['origen']}:p{metadatos['pagina']}:c{metadatos['chunk']}"


# Id estable por pagina y chunk: volver a indexar actualiza el chunk y no lo duplica.
# Lo que sobra se borra al final: si el embedding falla (cuota), el indice anterior queda intacto.
def indexar_documento(ruta, carpeta=CARPETA_INDICE, embeddings=None):
    chunks = leer_chunks(ruta)
    if not chunks:
        raise ValueError(f"El documento no tiene texto para indexar: {ruta}")
    for c in chunks:  # la carpeta de origen permite borrar despues los documentos que ya no estan en ella
        c.metadata["carpeta"] = Path(ruta).resolve().parent.name
    indice = abrir_indice_pdf(carpeta, embeddings)
    origen = chunks[0].metadata["origen"]
    viejos = indice.get(where={"origen": origen})["ids"]
    ids = [id_chunk(c.metadata) for c in chunks]
    indice.add_documents(chunks, ids=ids)  # mismo id: actualiza
    sobran = sorted(set(viejos) - set(ids))
    if sobran:
        indice.delete(ids=sobran)
    return indice


def archivos_indexables(carpeta_docs):
    return sorted([*Path(carpeta_docs).glob("*.txt"), *Path(carpeta_docs).glob("*.pdf")])


# Indexa todos los .txt y .pdf de una carpeta y borra del indice los documentos de esa misma carpeta que ya no
# estan (quitados o renombrados). Solo toca los chunks marcados con esa carpeta: indexar docs/ no borra corpus/.
# Se borra al final: si un embedding falla a mitad de camino, no se pierde nada. Devuelve (indice, huerfanos).
# ponytail: los chunks indexados antes de este cambio no tienen "carpeta" y no se borran: reindexa cada carpeta una vez.
def indexar_carpeta(carpeta_docs, carpeta=CARPETA_INDICE, embeddings=None, al_indexar=None):
    archivos = archivos_indexables(carpeta_docs)
    if not archivos:  # una carpeta vacia (o un error al copiarla) no debe vaciar el indice
        raise ValueError(f"No hay .txt ni .pdf para indexar en {carpeta_docs}")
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


# ---------- Etapa 4: recuperacion (sin LLM). Chroma devuelve distancia: menor = mas parecido
def recuperar(pregunta, indice, k=3):
    return indice.similarity_search_with_score(pregunta, k=k)


# ---------- Etapa 5: RAG propio con traza (servicio/rag_pdf.py y servicio/trazas.py)
def responder_pdf(pregunta, indice=None, modelo=None, k=None):
    from . import rag_pdf

    return rag_pdf.responder(pregunta, indice or abrir_indice_pdf(), modelo, k or rag_pdf.K)


def main(argumentos):
    comando = argumentos[0] if argumentos else "chunks"
    if comando == "preguntar":  # python -m ...documentos_pdf preguntar "pregunta" [carpeta]  (embedding + generacion)
        carpeta = Path(argumentos[2]) if len(argumentos) > 2 else CARPETA_INDICE
        from . import trazas

        resultado = responder_pdf(argumentos[1], abrir_indice_pdf(carpeta))
        print(resultado.completa())
        trazas.mostrar(resultado.eventos)  # el flujo de esta consulta: recuperacion, filtro, generacion y respuesta
        return 0
    if comando == "consultar":  # python -m ...documentos_pdf consultar "pregunta" [carpeta]  (1 embedding por consulta)
        carpeta = Path(argumentos[2]) if len(argumentos) > 2 else CARPETA_INDICE
        for chunk, distancia in recuperar(argumentos[1], abrir_indice_pdf(carpeta)):
            print(f"\n[{distancia:.3f}] {chunk.metadata['fuente']} chunk {chunk.metadata['chunk']}\n{chunk.page_content[:160]}...")
        return 0
    if comando == "indexar":  # python -m ...documentos_pdf indexar [archivo o carpeta] [carpeta_indice]  (gasta embeddings)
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
