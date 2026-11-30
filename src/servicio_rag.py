"""Gate 2: flujo RAG de punta a punta (cargar el índice, recuperar, filtrar, generar y citar).

Uso, desde la raíz del repositorio:
    python src/servicio_rag.py indexar                  (crea el índice solo si está vacío)
    python src/servicio_rag.py "tu pregunta"
    python src/servicio_rag.py evaluar                  (precisión y exhaustividad; usa la API de embeddings)
"""
import os
import re
import sys
from datetime import date

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_google_genai import ChatGoogleGenerativeAI

import logging_rag  #Filtro de inyección, trace_id, eventos JSON y consumo (Bloque 31)
import rag_indexer_asistente_social as indice  #Indexa y recarga el vector store (Bloques 24 y 25)
from configuracion import DOCS, RAIZ
from evaluacion_recuperacion import evaluar_recuperacion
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

#Preguntas sobre el corpus del servicio; los ids relevantes se etiquetaron leyendo cada chunk
CASOS = [
    ('¿Dónde actualizo mi tramo de Fonasa?', {'doc_0'}),
    ('¿En qué sitio actualizo los datos de mi hogar en el registro social?', {'doc_1'}),
    ('Somos cinco en la casa, ¿cómo se saca el ingreso de cada uno?', {'doc_2'}),
    ('¿El asistente me dice en qué tramo quedo?', {'doc_3'}),
    ('¿Puedo corregir algo que anoté sobre mi familia?', {'doc_4'}),
    ('¿Puedo poner mi RUT en una nota?', {'doc_5', 'doc_8'}),
    ('¿Por qué motivos puedo pedir que actualicen mi registro social?', {'doc_6', 'doc_7'}),
    ('¿Quién tiene que autorizar el envío de una solicitud?', {'doc_7'}),
    ('¿Qué pasa si el servicio se demora en contestar?', {'doc_10', 'doc_11'}),
    ('¿Cuánto cuesta cada consulta al modelo?', {'doc_12'}),
    ('¿Queda registro de lo que pregunto?', {'doc_9'}),
    ('¿El asistente decide si me corresponde un beneficio?', {'doc_13'}),
    ('¿Qué requisitos pide el Subsidio Único Familiar?', {'doc_14', 'doc_15'}),
    ('¿Dónde postulo al SUF y qué documentos llevo?', {'doc_16'}),
    ('¿Cuánto dura el SUF y con qué beneficios no es compatible?', {'doc_17'}),
    ('¿Qué requisitos pide el subsidio de agua potable?', {'doc_18', 'doc_19'}),
    ('¿Dónde pido la ayuda para pagar el agua y por cuánto tiempo dura?', {'doc_20'}),
    ('¿Qué edad y residencia exige la PGU?', {'doc_22', 'doc_23'}),
    ('Estoy pensionado en Capredena, ¿puedo recibir la PGU?', {'doc_23'}),
    ('¿Quiénes pueden pedir el subsidio al empleo?', {'doc_25', 'doc_26'}),
    ('¿En qué tramo del Registro Social debo estar para el subsidio al empleo?', {'doc_26'}),
    ('¿Dónde postulo al subsidio al empleo y cuántos meses dura?', {'doc_27'}),
]


#Un documento por sección "## ": la fuente dice qué líneas abrir y, si la sección la trae, la URL oficial
def secciones():
    lineas = CORPUS.read_text(encoding="utf-8").splitlines()
    inicios = [i for i, linea in enumerate(lineas) if linea.startswith("## ")] + [len(lineas)]
    documentos = []
    for desde, siguiente in zip(inicios, inicios[1:]):
        texto = "\n".join(lineas[desde:siguiente]).strip()
        url = re.search(r"https://\S+", texto)
        fuente = (f"{CORPUS.name}, sección {lineas[desde][3:]} "
                  f"(líneas {desde + 1}-{desde + len(texto.splitlines())})" + (f" {url.group()}" if url else ""))
        documentos.append(Document(page_content=texto, metadata={"fuente": fuente, "fecha": str(date.today())}))
    return documentos


#Crea el índice persistido. Si ya tiene documentos no hace nada: no reindexa ni gasta tokens
def indexar(carpeta=CARPETA_DB):
    total = indice.cargar_vectorstore(carpeta, COLECCION)._collection.count()
    if total:
        return total
    return indice.indexar_corpus(secciones(), carpeta, COLECCION)._collection.count()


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


#Mide la recuperación con el mismo índice y k del servicio y guarda el resultado
def evaluar(vectorstore):
    casos = [{"pregunta": pregunta, "ids_relevantes": ids} for pregunta, ids in CASOS]
    resultados = evaluar_recuperacion(vectorstore.as_retriever(search_kwargs={"k": K}), casos)
    precision = sum(r["precision"] for r in resultados) / len(resultados)
    recall = sum(r["recall"] for r in resultados) / len(resultados)
    maximo = sum(min(len(ids), K) / K for _, ids in CASOS) / len(CASOS)

    lineas = [f"Fecha: {date.today()}",
              f"Configuracion: chunks={vectorstore._collection.count()}, k={K}, chunk_size=300, chunk_overlap=45", "",
              "precision  recall  f1  pregunta -> recuperados | relevantes"]
    lineas += [f"{r['precision']:.2f}  {r['recall']:.2f}  {r['f1']:.2f}  {r['pregunta']} -> "
               f"{r['ids_recuperados']} | {sorted(ids)}" for r, (_, ids) in zip(resultados, CASOS)]
    lineas += ["", f"preguntas: {len(CASOS)}",
               f"promedio -> precision: {precision:.3f} (maximo posible con k={K}: {maximo:.3f})  recall: {recall:.3f}"]
    (DOCS / "resultados_evaluacion_gate2.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return lineas[-1]


if __name__ == "__main__":
    argumento = " ".join(sys.argv[1:]).strip()
    if argumento == "indexar":
        print(f"Chunks en el indice: {indexar()}")
    elif argumento == "evaluar":
        print(evaluar(cargar_indice()))
    else:
        pregunta = argumento or "¿Qué requisitos pide el subsidio de agua potable?"
        respuesta, _ = responder(pregunta, cargar_indice(), ChatGoogleGenerativeAI(model=MODELO, temperature=0))
        print(respuesta)
