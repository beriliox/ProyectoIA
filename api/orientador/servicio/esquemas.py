"""Define y documenta el JSON que recibe y devuelve el servicio."""

from pydantic import BaseModel, ConfigDict, Field, StrictBool


class Consulta(BaseModel):
    # La longitud se comprueba despues de quitar los espacios de los extremos
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=3,
        max_length=500,  # acota el costo de cada llamada al modelo
        description="Pregunta sobre tramites o beneficios, de 3 a 500 caracteres. Sin datos personales.",
        examples=["¿Qué edad y residencia exige la PGU?"],
    )


class Calculo(BaseModel):
    herramienta: str = Field(description="Nombre de la herramienta de calculo que se ejecuto.")
    resultado: str = Field(description="Lo que devolvio, o los datos que uso.")


class Respuesta(BaseModel):
    respuesta: str = Field(description="Orientacion, con citas numeradas como [1].")
    fuentes: list[str] = Field(description="Fuentes citadas; vacia si no hay informacion.")
    trace_id: str = Field(description="Identificador para seguir la consulta en los registros.")
    ruta: str | None = Field(default=None, description="Ruta que tomo la consulta: tramite, calculo, reclamo, "
                             "conversacion o fuera_de_tema. Se omite si se bloqueo antes de clasificarla o con el "
                             "RAG del Gate 2.")
    herramientas: list[Calculo] | None = Field(default=None, description="Herramientas de calculo usadas; se omite "
                                              "si no hubo calculo.")
    guardada: bool | None = Field(default=None, description="Solo si se envio un codigo de historial: si quedo guardada.")


class NuevoHistorial(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    alias: str = Field(min_length=1, max_length=50, description="Nombre inventado. Sin RUT ni correo.", examples=["Luna"])
    consentimiento: StrictBool = Field(description="true: acepta que se guarden sus preguntas y respuestas.")


class HistorialCreado(BaseModel):
    alias: str = Field(description="Alias guardado.")
    codigo: str = Field(description="Llave del historial. Se muestra solo esta vez: sin ella no se puede recuperar.")


class ConsultaGuardada(BaseModel):
    pregunta: str = Field(description="Pregunta, con RUT y correo ocultos.")
    respuesta: str = Field(description="Orientacion entregada.")
    fuentes: list[str] = Field(description="Fuentes citadas.")
    trace_id: str | None = Field(default=None, description="Traza de la consulta, para seguirla en los registros.")
    creada_en: str = Field(description="Fecha y hora en formato ISO 8601.")


class HistorialVisto(BaseModel):
    alias: str = Field(description="Alias del historial.")
    consultas: list[ConsultaGuardada] = Field(description="Consultas guardadas, en orden.")


class Seccion(BaseModel):
    codigo: str = Field(description="Codigo de la seccion, como sec_12.")
    texto: str = Field(description="Texto publicado que respalda las respuestas.")
    fuente: str = Field(description="Archivo, seccion, lineas y direccion oficial si la tiene.")


class Fuente(BaseModel):
    fuente: str = Field(description="Archivo, numero y titulo de la seccion, como aparece en la cita.")
    texto: str = Field(description="Texto de la seccion del corpus.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla.")
    problema: str = Field(description="Regla que incumple.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Codigo estable del error.")
    mensaje: str = Field(description="Explicacion para quien usa la API.")
    campos: list[CampoInvalido] | None = Field(default=None, description="Detalle por campo, si aplica.")
