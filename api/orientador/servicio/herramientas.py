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

# Registro Social de Hogares: "Orientaciones para el calculo de la Calificacion Socioeconomica" (MDSF, Res. Ex. 082),
# paginas 10 a 14. Indice de necesidades IN = N^0,7 + un coeficiente por integrante segun su edad (sin discapacidad).
# Ingreso corregido = ingreso del hogar / IN. Los montos que separan los tramos no vienen en el documento.
COEFICIENTES = ((5, 0.40), (14, 0.30), (17, 0.09), (59, 0.0), (74, 0.61), (200, 0.75))  # (hasta que edad, valor)


def indice_necesidades(integrantes, edades=()):
    return integrantes ** 0.7 + sum(next(v for tope, v in COEFICIENTES if edad <= tope) for edad in edades)


class ArgumentosRSH(BaseModel):
    ingreso_hogar: int = Field(ge=0, le=1_000_000_000, description="Ingreso mensual del hogar en pesos. "
                               "'600 mil', '600.000' y tambien '600,000 mil' son 600000.")
    integrantes: int = Field(default=1, ge=1, le=30, description="Personas del hogar, contando a quien pregunta: "
                             "con 3 cargas que viven con la persona son 4.")
    edades: list[int] = Field(default_factory=list, description="Solo las edades que la persona haya dicho; "
                              "nunca las inventes.")

@tool(args_schema=ArgumentosRSH)
def calcular_ingreso_corregido_rsh(ingreso_hogar: int, integrantes: int = 1, edades: list[int] | None = None) -> str:
    """Calcula el ingreso equivalente corregido del Registro Social de Hogares, la base de la calificacion."""
    edades = edades or []
    integrantes = max(integrantes, len(edades))
    indice = indice_necesidades(integrantes, edades)
    n = f"{indice:.2f}".replace(".", ",")
    supuesto = (f"Consideré las edades que indicaste ({', '.join(map(str, edades))}) y ninguna discapacidad." if edades
                else "No indicaste edades, así que calculé como si todos fueran adultos de 18 a 59 años sin "
                     "discapacidad. Con niños, adultos mayores o discapacidad, tu ingreso corregido sería menor.")
    return (
        "No puedo decirte tu tramo exacto del Registro Social de Hogares (40%, 50%, 60%, 70%, 80%, 90% o 100%): "
        "lo asigna el Estado con los ingresos de los últimos 12 meses y revisando bienes y servicios, y los montos "
        "que separan cada tramo no vienen en mis fuentes.\n\n"
        "Sí puedo calcular tu ingreso corregido, que es la base del tramo:\n"
        f"- Ingreso del hogar: {pesos(ingreso_hogar)} al mes\n"
        f"- Integrantes: {integrantes}\n"
        f"- Índice de necesidades: {n}\n"
        f"- Ingreso corregido: {pesos(int(ingreso_hogar / indice))} al mes ({pesos(ingreso_hogar)} dividido por {n})\n\n"
        f"{supuesto}\n"
        "Tu tramo está en la Cartola Hogar, en https://www.ventanillaunicasocial.gob.cl.")


HERRAMIENTAS = {h.name: h for h in [calcular_tramo_fonasa, calcular_ingreso_por_integrante]}
