"""Modelos Pydantic de entrada y salida."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

# Límites del BME280: de -40 a 85 °C y de 0 a 100 % de humedad relativa.
# El DHT22 de la simulación (hasta 80 °C) queda dentro de ese rango.
TEMP_MIN, TEMP_MAX = -40, 85
HUMEDAD_MIN, HUMEDAD_MAX = 0, 100

ESTRICTO = ConfigDict(extra="forbid", allow_inf_nan=False)


class CredencialesDispositivo(BaseModel):
    model_config = ESTRICTO

    sensor_id: str = Field(min_length=1, max_length=50)
    clave: SecretStr = Field(min_length=1, max_length=256)


class Token(BaseModel):
    access_token: str = Field(min_length=1)
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Segundos de vigencia del token")


class LecturaNueva(BaseModel):
    """Solo mediciones. El dispositivo se toma del token, nunca del cuerpo."""

    model_config = ESTRICTO

    temp: float = Field(strict=True, ge=TEMP_MIN, le=TEMP_MAX, description="Temperatura en °C")
    humedad: float = Field(strict=True, ge=HUMEDAD_MIN, le=HUMEDAD_MAX,
                           description="Humedad relativa en %")


class LecturaCorreccion(BaseModel):
    """Corrección parcial: se envía al menos un campo y null no se acepta."""

    model_config = ESTRICTO

    temp: float = Field(default=None, strict=True, ge=TEMP_MIN, le=TEMP_MAX,
                        description="Temperatura en °C")
    humedad: float = Field(default=None, strict=True, ge=HUMEDAD_MIN, le=HUMEDAD_MAX,
                           description="Humedad relativa en %")


class Lectura(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: str
    temp: float
    humedad: float
    created_at: datetime = Field(description="Fecha de creación en UTC")
    updated_at: datetime | None = Field(description="Fecha de la última corrección en UTC")


class PromedioDiario(BaseModel):
    fecha: date = Field(description="Día en UTC")
    temp_promedio: float
    humedad_promedio: float
    total_lecturas: int


class Mensaje(BaseModel):
    detail: str
