"""Conexion a la base de datos del orientador (PostgreSQL)."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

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
    return create_engine(url or url_bd(), pool_pre_ping=True)
