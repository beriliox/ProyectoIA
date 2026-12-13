"""Historial por alias (RF-08): se crea con consentimiento, se ve con un codigo y se puede borrar.

No pide RUT, correo ni contrasena, y nada de eso llega a la base (RNF-08): se oculta antes de guardar.
"""

import hashlib
import secrets
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .rag_orientador import ocultar_datos

LETRAS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I/L: el codigo se copia a mano
LARGO_ALIAS = 50


class Base(DeclarativeBase):
    pass


class Historial(Base):
    __tablename__ = "historiales"
    id: Mapped[int] = mapped_column(primary_key=True)
    alias: Mapped[str] = mapped_column(String(LARGO_ALIAS))
    codigo_huella: Mapped[str] = mapped_column(String(64), unique=True)  # el codigo es la llave: no se guarda en claro
    consentimiento_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Consulta(Base):
    __tablename__ = "consultas"
    id: Mapped[int] = mapped_column(primary_key=True)
    historial_id: Mapped[int] = mapped_column(ForeignKey("historiales.id", ondelete="CASCADE"), index=True)
    pregunta: Mapped[str] = mapped_column(Text)
    respuesta: Mapped[str] = mapped_column(Text)
    fuentes: Mapped[list] = mapped_column(JSON)
    trace_id: Mapped[str | None] = mapped_column(String(30))  # une la consulta con su traza (logs/trazas.jsonl)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SinConsentimiento(ValueError):
    pass


def _huella_codigo(codigo):
    return hashlib.sha256(codigo.strip().upper().encode("utf-8")).hexdigest()


def _ahora():
    return datetime.now(timezone.utc)


def _buscar(sesion, codigo):
    return sesion.scalar(select(Historial).where(Historial.codigo_huella == _huella_codigo(codigo)))


def existe(sesion, codigo):
    return _buscar(sesion, codigo) is not None


# Devuelve el codigo, que solo se muestra esta vez
def crear_historial(sesion, alias, consentimiento):
    if consentimiento is not True:
        raise SinConsentimiento("Sin consentimiento no se guarda historial")
    alias = ocultar_datos(alias.strip())[0]
    if not 1 <= len(alias) <= LARGO_ALIAS:
        raise ValueError(f"El alias debe tener de 1 a {LARGO_ALIAS} caracteres")
    codigo = "-".join("".join(secrets.choice(LETRAS) for _ in range(4)) for _ in range(3))
    sesion.add(Historial(alias=alias, codigo_huella=_huella_codigo(codigo), consentimiento_en=_ahora()))
    sesion.commit()
    return codigo


# False si el codigo no existe: no se guarda nada
def guardar_consulta(sesion, codigo, pregunta, respuesta, fuentes, trace_id=None):
    historial = _buscar(sesion, codigo)
    if historial is None:
        return False
    sesion.add(Consulta(historial_id=historial.id, pregunta=ocultar_datos(pregunta)[0], respuesta=ocultar_datos(respuesta)[0],
                        fuentes=[ocultar_datos(f)[0] for f in fuentes], trace_id=trace_id, creada_en=_ahora()))
    sesion.commit()
    return True


# Memoria de la conversacion, de la mas antigua a la mas nueva, como (pregunta, respuesta). Las ultimas n van
# completas; las ANTERIORES previas se condensan a lo que dijo la persona (respuesta vacia): ahi estan los datos
# de su caso (ingreso, cargas, comuna) y son mucho mas cortas que las respuestas, que eran sobre otra pregunta.
# ponytail: condensa sin llamar al modelo; un resumen con el modelo cuesta una llamada por consulta.
TURNOS = 4
ANTERIORES = 6


def ultimos_turnos(sesion, codigo, n=TURNOS, anteriores=ANTERIORES):
    historial = _buscar(sesion, codigo)
    if historial is None:
        return []
    filas = sesion.scalars(select(Consulta).where(Consulta.historial_id == historial.id)
                           .order_by(Consulta.id.desc()).limit(n + anteriores))
    turnos = [(c.pregunta, c.respuesta) for c in reversed(list(filas))]
    return [(p, "") for p, _ in turnos[:-n]] + turnos[-n:]


# None si el codigo no existe
def ver_historial(sesion, codigo):
    historial = _buscar(sesion, codigo)
    if historial is None:
        return None
    consultas = sesion.scalars(select(Consulta).where(Consulta.historial_id == historial.id).order_by(Consulta.id))
    return {"alias": historial.alias,
            "consultas": [{"pregunta": c.pregunta, "respuesta": c.respuesta, "fuentes": c.fuentes,
                           "trace_id": c.trace_id, "creada_en": c.creada_en.isoformat()} for c in consultas]}


# Borra las consultas; el alias y su codigo siguen existiendo (CA-07: el historial queda en 0)
def borrar_historial(sesion, codigo):
    historial = _buscar(sesion, codigo)
    if historial is None:
        return False
    sesion.execute(delete(Consulta).where(Consulta.historial_id == historial.id))
    sesion.commit()
    return True
