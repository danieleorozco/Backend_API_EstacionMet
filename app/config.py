"""Ajustes de la API. Se leen de .env o de las variables de entorno."""
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parent.parent


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", env_file_encoding="utf-8",
                                      extra="ignore")

    db_host: str = Field("127.0.0.1", min_length=1)
    db_puerto: int = Field(3306, ge=1, le=65535)
    db_usuario: str = Field(min_length=1)
    db_clave: SecretStr
    db_nombre: str = Field(min_length=1)
    jwt_secreto: SecretStr
    jwt_algoritmo: Literal["HS256", "HS384", "HS512"] = "HS256"
    token_expira_minutos: int = Field(30, ge=1, le=1440)


def cargar() -> Ajustes:
    """Lee los ajustes y se niega a continuar con valores faltantes o de ejemplo."""
    try:
        valores = Ajustes()
    except ValidationError as error:
        campos = ", ".join(sorted({str(e["loc"][0]).upper() for e in error.errors()}))
        raise RuntimeError(f"Revise {campos} en .env.") from None
    textos = (valores.db_host, valores.db_usuario, valores.db_nombre,
              valores.db_clave.get_secret_value(), valores.jwt_secreto.get_secret_value())
    if any("REEMPLAZAR" in texto for texto in textos):
        raise RuntimeError("Reemplace los valores de ejemplo (REEMPLAZAR) en .env.")
    if len(valores.jwt_secreto.get_secret_value().encode()) < 32:
        raise RuntimeError("JWT_SECRETO debe tener al menos 32 caracteres. Genere uno nuevo.")
    return valores


ajustes = cargar()
