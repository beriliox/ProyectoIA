"""Define y documenta el JSON que recibe y devuelve el servicio."""

from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    # La longitud se comprueba despues de quitar los espacios de los extremos
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=3,
        max_length=500,  # acota el costo de cada llamada al modelo
        description="Pregunta sobre tramites o beneficios, de 3 a 500 caracteres. Sin datos personales.",
        examples=["¿Qué edad y residencia exige la PGU?"],
    )


class Respuesta(BaseModel):
    respuesta: str = Field(description="Orientacion, con citas numeradas como [1].")
    fuentes: list[str] = Field(description="Fuentes citadas; vacia si no hay informacion.")
    trace_id: str = Field(description="Identificador para seguir la consulta en los registros.")


class Seccion(BaseModel):
    codigo: str = Field(description="Codigo de la seccion, como sec_12.")
    texto: str = Field(description="Texto publicado que respalda las respuestas.")
    fuente: str = Field(description="Archivo, seccion, lineas y direccion oficial si la tiene.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla.")
    problema: str = Field(description="Regla que incumple.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Codigo estable del error.")
    mensaje: str = Field(description="Explicacion para quien usa la API.")
    campos: list[CampoInvalido] | None = Field(default=None, description="Detalle por campo, si aplica.")
