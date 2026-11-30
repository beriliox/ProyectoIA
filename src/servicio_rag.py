"""Gate 2: flujo RAG de punta a punta (cargar el índice, recuperar, filtrar, generar y citar).

Uso, desde la raíz del repositorio:
    python src/servicio_rag.py indexar                  (crea el índice solo si está vacío)
    python src/servicio_rag.py "tu pregunta"
"""
import os
import sys
from datetime import date

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_google_genai import ChatGoogleGenerativeAI

import logging_rag  #Filtro de inyección, trace_id, eventos JSON y consumo (Bloque 31)
import rag_indexer_asistente_social as indice  #Indexa y recarga el vector store (Bloques 24 y 25)
from configuracion import RAIZ
from prevencion_prompt_inyection import detectar_inyeccion
from rag_indexer import formatear_contexto

load_dotenv()
if os.getenv("API_KEY"):  #El README pide API_KEY; los embeddings de LangChain buscan GOOGLE_API_KEY
    os.environ.setdefault("GOOGLE_API_KEY", os.environ["API_KEY"])

CARPETA_DB = str(RAIZ / "indice_gate2")
COLECCION = "asistente_social"
CORPUS = RAIZ / "corpus_tramites.txt"
MODELO = "gemini-3.5-flash-lite"
K = 3
SIN_RESPUESTA = "No tengo contexto confiable para responder esa consulta."


#Crea el índice persistido. Si ya tiene documentos no hace nada: no reindexa ni gasta tokens
def indexar(carpeta=CARPETA_DB):
    total = indice.cargar_vectorstore(carpeta, COLECCION)._collection.count()
    if total:
        return total
    documento = Document(page_content=CORPUS.read_text(encoding="utf-8"),
                         metadata={"fuente": CORPUS.name, "fecha": str(date.today())})
    return indice.indexar_corpus([documento], carpeta, COLECCION)._collection.count()


def cargar_indice(carpeta=CARPETA_DB):
    vectorstore = indice.cargar_vectorstore(carpeta, COLECCION)
    if not vectorstore._collection.count():
        raise ValueError("El indice esta vacio. Ejecuta primero: python src/servicio_rag.py indexar")
    return vectorstore


#Devuelve (respuesta con sus fuentes, lista de fuentes). Sin contexto confiable no llama al modelo
def responder(pregunta, vectorstore, modelo, k=K):
    documentos = vectorstore.similarity_search(pregunta, k=k)
    hay_contexto = any(not detectar_inyeccion(d.page_content) for d in documentos)
    resultado = logging_rag.procesar_consulta(pregunta, documentos, modelo if hay_contexto else None)
    if resultado["respuesta"] is None:  #Consulta bloqueada o todo el contexto descartado
        return SIN_RESPUESTA, []

    _, citas = formatear_contexto(resultado["limpios"])  #La misma numeración [n] que vio el modelo
    referencias = "; ".join(f"[{numero}] {fuente}" for numero, fuente in citas.items())
    return f"{resultado['respuesta']}\n\nFuentes: {referencias}", sorted(set(citas.values()))


if __name__ == "__main__":
    argumento = " ".join(sys.argv[1:]).strip()
    if argumento == "indexar":
        print(f"Chunks en el indice: {indexar()}")
    else:
        pregunta = argumento or "¿Qué requisitos pide el subsidio de agua potable?"
        respuesta, _ = responder(pregunta, cargar_indice(), ChatGoogleGenerativeAI(model=MODELO, temperature=0))
        print(respuesta)
