from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    pregunta: str = Field(
        min_length=3,
        max_length=500,
        description="Pregunta sobre tramites o beneficios, entre 3 y 500 caracteres. Sin datos personales.",
        examples=["¿Qué edad y residencia exige la PGU?"],
    )


class Respuesta(BaseModel):
    respuesta: str = Field(description="Orientacion, con citas numeradas como [1].")
    fuentes: list[str] = Field(description="Fuentes citadas en la respuesta; vacia si no cita ninguna.")
    trace_id: str = Field(description="Identificador para seguir la consulta en los registros.")
