"""Herramientas que el modelo puede pedir: calculos exactos en Python, en vez de dejarlos a su aritmetica."""

from langchain_core.tools import tool
from pydantic import BaseModel, Field

# Reglas de corpus/fonasa.txt, seccion 1 "Tramos de Fonasa" (vigencia 1 de mayo de 2026). Con 3 o mas cargas
# se baja un tramo (C -> B y D -> C). El tramo A no depende del ingreso: personas carentes de recursos o
# causantes de subsidio familiar.
# ponytail: valores copiados del corpus; tests/test_herramientas.py falla si fonasa.txt deja de traerlos.
TOPE_B = 553_553
TOPE_C = 808_187
CARGAS_PARA_BAJAR = 3


def tramo_fonasa(ingreso_mensual, cargas=0):
    baja = cargas >= CARGAS_PARA_BAJAR
    if ingreso_mensual <= TOPE_B:
        return "B"
    if ingreso_mensual <= TOPE_C:
        return "B" if baja else "C"
    return "C" if baja else "D"


def pesos(n):
    return "$" + f"{n:,}".replace(",", ".")


class ArgumentosTramo(BaseModel):
    ingreso_mensual: int = Field(ge=0, le=100_000_000,
                                 description="Ingreso imponible mensual en pesos chilenos, como 600000 para '600 mil'.")
    cargas: int = Field(default=0, ge=0, le=20, description="Numero de cargas familiares; 0 si no se menciona.")


@tool(args_schema=ArgumentosTramo)
def calcular_tramo_fonasa(ingreso_mensual: int, cargas: int = 0) -> str:
    """Calcula el tramo de Fonasa (B, C o D) segun el ingreso imponible mensual y el numero de cargas."""
    tramo = tramo_fonasa(ingreso_mensual, cargas)
    return (f"Tramo {tramo} para un ingreso imponible mensual de {pesos(ingreso_mensual)} con {cargas} cargas. "
            f"Reglas: B hasta {pesos(TOPE_B)}; C hasta {pesos(TOPE_C)}; D sobre eso; con {CARGAS_PARA_BAJAR} o mas "
            "cargas se baja un tramo. Si la persona carece de recursos o es causante de subsidio familiar, "
            "corresponde el tramo A, sin importar este calculo.")


class ArgumentosIngreso(BaseModel):
    ingreso_hogar: int = Field(ge=0, le=1_000_000_000, description="Suma de los ingresos mensuales del hogar, en pesos.")
    integrantes: int = Field(ge=1, le=30, description="Numero de personas que viven en el hogar.")


@tool(args_schema=ArgumentosIngreso)
def calcular_ingreso_por_integrante(ingreso_hogar: int, integrantes: int) -> str:
    """Divide el ingreso mensual del hogar por el numero de integrantes (ingreso per capita)."""
    return (f"Ingreso por integrante: {pesos(ingreso_hogar // integrantes)} al mes ({pesos(ingreso_hogar)} entre "
            f"{integrantes} integrantes). Es solo una division: la calificacion socioeconomica del Registro Social "
            "de Hogares la calcula el Estado con mas datos.")


HERRAMIENTAS = {h.name: h for h in [calcular_tramo_fonasa, calcular_ingreso_por_integrante]}
