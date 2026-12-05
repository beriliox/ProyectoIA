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


# Un Document por pagina. "fuente" es obligatoria: servicio_rag.responder la lee para citar [n]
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


def main(argumentos):
    ruta = Path(argumentos[0]) if argumentos else DOCS / "bono_30.pdf"
    paginas = leer_pdf(ruta)
    chunks = trocear(paginas)
    print(f"{ruta.name}: {len(paginas)} paginas, {sum(len(p.page_content) for p in paginas)} caracteres, {len(chunks)} chunks")
    for c in chunks:
        print(f"\n--- {c.metadata['fuente']} chunk {c.metadata['chunk']} ({len(c.page_content)} caracteres)\n{c.page_content}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
