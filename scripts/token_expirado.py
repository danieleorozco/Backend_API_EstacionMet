"""Firma un token ya vencido de un dispositivo, para la prueba de Postman.

Uso, desde la raíz del proyecto:

    python -m scripts.token_expirado ESP32-01

El token tiene la firma correcta y los permisos del dispositivo, pero venció hace una hora.
"""
import argparse
import sys
from datetime import timedelta

import jwt

from app.config import ajustes
from app.db import SesionLocal
from app.modelos import ahora_utc
from app.seguridad import buscar_sensor


def main() -> int:
    parser = argparse.ArgumentParser(description="Firma un token vencido para las pruebas.")
    parser.add_argument("sensor_id", help="Dispositivo registrado, por ejemplo ESP32-01")
    args = parser.parse_args()

    with SesionLocal() as db:
        sensor = buscar_sensor(db, args.sensor_id)
        if sensor is None:
            print(f"El dispositivo {args.sensor_id} no existe.", file=sys.stderr)
            return 1
        ahora = ahora_utc()
        claims = {"sub": sensor.sensor_id, "scope": " ".join(sorted(sensor.permisos)),
                  "iat": ahora - timedelta(hours=2), "exp": ahora - timedelta(hours=1)}
    print(jwt.encode(claims, ajustes.jwt_secreto.get_secret_value(), algorithm=ajustes.jwt_algoritmo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
