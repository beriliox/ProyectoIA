"""Carga de PDF a la base vectorial. Etapas 1 y 2: leer el PDF y partirlo en chunks (sin API ni costo)."""

import re
import sys
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

DOCS = Path(__file__).resolve().parents[1] / "docs"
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

    return GoogleGenerativeAIEmbeddings(model=rag_pdf.MODELO_EMBEDDINGS)


def abrir_indice_pdf(carpeta=CARPETA_INDICE, embeddings=None):
    from langchain_chroma import Chroma

    return Chroma(persist_directory=str(carpeta), collection_name=COLECCION_PDF,
                  embedding_function=embeddings or embeddings_gemini())


def id_chunk(metadatos):
    return f"{metadatos['origen']}:p{metadatos['pagina']}:c{metadatos['chunk']}"


# Id estable por pagina y chunk: volver a indexar actualiza el chunk y no lo duplica.
# Antes se borra lo que ese PDF tenia indexado, para que un chunk que ya no existe no quede de huerfano.
def indexar_pdf(ruta, carpeta=CARPETA_INDICE, embeddings=None):
    chunks = trocear(leer_pdf(ruta))
    if not chunks:
        raise ValueError(f"El PDF no tiene texto para indexar: {ruta}")
    indice = abrir_indice_pdf(carpeta, embeddings)
    origen = chunks[0].metadata["origen"]
    viejos = indice.get(where={"origen": origen})["ids"]
    if viejos:
        indice.delete(ids=viejos)
    ids = [id_chunk(c.metadata) for c in chunks]
    indice.add_documents(chunks, ids=ids)
    return indice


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
    ruta = Path(argumentos[1]) if len(argumentos) > 1 else DOCS / "bono_30.pdf"
    if comando == "indexar":  # python -m ...documentos_pdf indexar [pdf] [carpeta]  (gasta embeddings)
        carpeta = Path(argumentos[2]) if len(argumentos) > 2 else CARPETA_INDICE
        pdfs = sorted(ruta.glob("*.pdf")) if ruta.is_dir() else [ruta]  # una carpeta indexa todos sus PDF
        for pdf in pdfs:
            indice = indexar_pdf(pdf, carpeta)
            print(f"{pdf.name}: indexado ({indice._collection.count()} chunks en total en {carpeta})")
        return 0
    paginas = leer_pdf(ruta)
    chunks = trocear(paginas)
    print(f"{ruta.name}: {len(paginas)} paginas, {sum(len(p.page_content) for p in paginas)} caracteres, {len(chunks)} chunks")
    for c in chunks:
        print(f"\n--- {c.metadata['fuente']} chunk {c.metadata['chunk']} ({len(c.page_content)} caracteres)\n{c.page_content}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
