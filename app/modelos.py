"""Tablas de MySQL: sensores y datos_sensores. Se crean con sql/esquema.sql."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Double, ForeignKey, Index, String, TypeDecorator
from sqlalchemy.dialects.mysql import BIGINT, INTEGER, SET
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PERMISOS = ("lecturas:crear", "lecturas:leer", "lecturas:actualizar")


def ahora_utc() -> datetime:
    """Hora actual en UTC, sin fracciones de segundo (DATETIME no las guarda)."""
    return datetime.now(timezone.utc).replace(microsecond=0)


class FechaUTC(TypeDecorator):
    """DATETIME de MySQL que siempre se guarda y se lee en UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None or value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        return None if value is None else value.replace(tzinfo=timezone.utc)


class Base(DeclarativeBase):
    pass


class Sensor(Base):
    """Un dispositivo IoT (placa o nodo) que puede autenticarse."""

    __tablename__ = "sensores"

    id: Mapped[int] = mapped_column(INTEGER(unsigned=True), primary_key=True, autoincrement=True)
    sensor_id: Mapped[str] = mapped_column(String(50), unique=True)
    clave_hash: Mapped[str] = mapped_column(String(255))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    permisos: Mapped[set[str]] = mapped_column(SET(*PERMISOS), default=set)
    created_at: Mapped[datetime] = mapped_column(FechaUTC, default=ahora_utc)


class DatoSensor(Base):
    """Una medición enviada por un dispositivo."""

    __tablename__ = "datos_sensores"
    __table_args__ = (Index("ix_datos_sensores_sensor_fecha", "sensor_id", "created_at"),)

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    sensor_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("sensores.sensor_id", onupdate="CASCADE", ondelete="RESTRICT"))
    temp: Mapped[float] = mapped_column(Double)
    humedad: Mapped[float] = mapped_column(Double)
    created_at: Mapped[datetime] = mapped_column(FechaUTC, default=ahora_utc)
    updated_at: Mapped[datetime | None] = mapped_column(FechaUTC, default=None)
