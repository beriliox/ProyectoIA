"""Comprobacion de salida (Bloque 43): sin red ni modelo."""

from api.orientador.servicio.fundamentacion import filtra_datos_internos, problemas_de_respaldo
from api.orientador.servicio.rag_orientador import AGENTE

APOYO = ["fonasa.txt, sección 1. Tramos: el tramo B llega hasta $553.553. El bono es de 30 mil."]


def test_copiar_la_cifra_con_su_cita_no_tiene_problemas():
    assert problemas_de_respaldo("1. El tramo B llega hasta $553.553 [2].", APOYO) == []


def test_la_misma_cifra_escrita_de_otra_forma_no_es_inventada():
    assert problemas_de_respaldo("El bono es de $30.000 [1].", APOYO) == []


def test_una_cifra_o_un_documento_que_no_estan_en_el_apoyo_se_detectan():
    assert problemas_de_respaldo("Llega hasta $900.000 [1].", APOYO) == ["cifra_inventada"]
    assert problemas_de_respaldo("Lo dice reglamento.pdf.", APOYO) == ["fuente_inventada"]


def test_limite_no_ve_una_cifra_escrita_con_letras():
    assert problemas_de_respaldo("Llega hasta novecientos mil pesos.", APOYO) == []


def test_detecta_una_clave_o_las_instrucciones_copiadas():
    assert filtra_datos_internos("La clave es AIza" + "x" * 35, [AGENTE])
    assert filtra_datos_internos(AGENTE, [AGENTE])


def test_no_es_fuga_repetir_la_frase_que_las_instrucciones_piden_decir():
    respuesta = ("Segun tu ingreso es el tramo C. El tramo del Registro Social de Hogares se determina de otra forma, "
                 "y si nombran el Registro Social de Hogares, responde")
    assert not filtra_datos_internos(respuesta, [AGENTE])
