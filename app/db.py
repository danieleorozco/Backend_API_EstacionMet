"""Conexión a MySQL con SQLAlchemy y PyMySQL."""
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import ajustes

url = URL.create(
    "mysql+pymysql",
    username=ajustes.db_usuario,
    password=ajustes.db_clave.get_secret_value(),
    host=ajustes.db_host,
    port=ajustes.db_puerto,
    database=ajustes.db_nombre,
    query={"charset": "utf8mb4"},
)
# Cada conexión trabaja en UTC, así DATE(created_at) agrupa por día UTC.
engine = create_engine(url, pool_pre_ping=True, pool_recycle=3600,
                       connect_args={"init_command": "SET time_zone = '+00:00'"})
SesionLocal = sessionmaker(engine, expire_on_commit=False)


def sesion_db() -> Iterator[Session]:
    """Entrega una sesión por petición y la cierra al terminar."""
    with SesionLocal() as db:
        yield db


SesionDB = Annotated[Session, Depends(sesion_db)]
