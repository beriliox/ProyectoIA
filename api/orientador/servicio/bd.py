"""Conexion a la base de datos del orientador (PostgreSQL)."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


# Por omision apunta al Postgres de compose.yml visto desde tu equipo (127.0.0.1:5433). Dentro de Compose la API
# recibe POSTGRES_HOST=db. DATABASE_URL, si existe, manda sobre todo lo demas.
def url_bd():
    directa = os.getenv("DATABASE_URL")
    if directa:  # SQLAlchemy necesita saber que el driver es psycopg 3
        return directa.replace("postgresql://", "postgresql+psycopg://", 1)
    return URL.create(
        "postgresql+psycopg", username=os.getenv("POSTGRES_USER", "orientador"), password=os.getenv("POSTGRES_PASSWORD"),
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"), port=int(os.getenv("POSTGRES_PORT", "5433")),
        database=os.getenv("POSTGRES_DB", "orientador"))


def crear_motor(url=None):
    url = url or url_bd()
    # Si Postgres no esta, falla en 5 s en vez de dejar la peticion colgada
    espera = {"connect_timeout": 5} if str(url).startswith("postgresql") else {}
    return create_engine(url, pool_pre_ping=True, connect_args=espera)


_motor = None


# Dependencia de FastAPI. El motor se crea la primera vez y la sesion no se conecta hasta la primera consulta
def abrir_sesion():
    global _motor
    if _motor is None:
        _motor = crear_motor()
    with Session(_motor) as sesion:
        yield sesion
