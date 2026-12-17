"""Claves con Argon2 y JWT de dispositivos.

Adaptado de la documentación de FastAPI (OAuth2 con JWT y scopes) a la identidad de
los dispositivos, con dos diferencias deliberadas: los permisos salen solo de la base
de datos y un permiso faltante responde 403.
"""
from datetime import timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import ajustes
from app.db import SesionDB
from app.esquemas import Token
from app.modelos import Sensor, ahora_utc

password_hash = PasswordHash.recommended()
# Se verifica aunque el dispositivo no exista, para que la respuesta tarde lo mismo.
DUMMY_HASH = password_hash.hash("clave-ficticia")

# Los permisos no se declaran como scopes: el cliente no puede elegirlos.
oauth = OAuth2PasswordBearer(tokenUrl="api/auth/token", auto_error=False,
                             description="En username ingrese el sensor_id y en password "
                                         "la clave del dispositivo.")


def no_autorizado(detalle: str) -> HTTPException:
    return HTTPException(401, detalle, headers={"WWW-Authenticate": "Bearer"})


def buscar_sensor(db: Session, sensor_id: str) -> Sensor | None:
    return db.scalar(select(Sensor).where(Sensor.sensor_id == sensor_id))


def autenticar(db: Session, sensor_id: str, clave: str) -> Sensor:
    """Comprueba que el dispositivo existe, que su clave es correcta y que está activo."""
    sensor = buscar_sensor(db, sensor_id)
    if sensor is None:
        password_hash.verify(clave, DUMMY_HASH)
        raise no_autorizado("Credenciales incorrectas")
    if not password_hash.verify(clave, sensor.clave_hash):
        raise no_autorizado("Credenciales incorrectas")
    if not sensor.activo:
        raise no_autorizado("Dispositivo inactivo")
    return sensor


def emitir_token(sensor: Sensor) -> Token:
    """Firma un JWT con el dispositivo en sub y los permisos de su registro."""
    ahora = ahora_utc()
    expira = ahora + timedelta(minutes=ajustes.token_expira_minutos)
    claims = {"sub": sensor.sensor_id, "scope": " ".join(sorted(sensor.permisos)),
              "iat": ahora, "exp": expira}
    firmado = jwt.encode(claims, ajustes.jwt_secreto.get_secret_value(),
                         algorithm=ajustes.jwt_algoritmo)
    return Token(access_token=firmado, expires_in=int((expira - ahora).total_seconds()))


def dispositivo_actual(security_scopes: SecurityScopes,
                       token: Annotated[str | None, Depends(oauth)], db: SesionDB) -> Sensor:
    """Valida firma, expiración, estado del dispositivo y permiso requerido."""
    if not token:
        raise no_autorizado("Se requiere un token")
    try:
        payload = jwt.decode(token, ajustes.jwt_secreto.get_secret_value(),
                             algorithms=[ajustes.jwt_algoritmo],
                             options={"require": ["sub", "exp", "iat"]})
    except ExpiredSignatureError:
        raise no_autorizado("Token expirado") from None
    except InvalidTokenError:
        raise no_autorizado("Token inválido") from None
    sensor = buscar_sensor(db, payload["sub"])
    if sensor is None or not sensor.activo:
        raise no_autorizado("Dispositivo inexistente o inactivo")
    en_token = set(str(payload.get("scope", "")).split())
    for permiso in security_scopes.scopes:
        # Debe estar en el token y seguir concedido en la base de datos.
        if permiso not in en_token or permiso not in sensor.permisos:
            raise HTTPException(403, f"Permiso insuficiente: {permiso}")
    return sensor
