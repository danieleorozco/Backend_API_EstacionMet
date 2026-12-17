"""Registra un dispositivo en la tabla sensores y muestra su clave una sola vez.

Uso, desde la raíz del proyecto:

    python -m scripts.registrar_sensor ESP32-01 --permisos lecturas:crear lecturas:leer lecturas:actualizar
    python -m scripts.registrar_sensor ESP32-04 --permisos lecturas:leer --inactivo
    python -m scripts.registrar_sensor ESP32-01 --nueva-clave

En la base de datos solo se guarda el hash Argon2 de la clave.
"""
import argparse
import secrets
import sys

from app.db import SesionLocal
from app.modelos import PERMISOS, Sensor, ahora_utc
from app.seguridad import buscar_sensor, password_hash


def main() -> int:
    parser = argparse.ArgumentParser(description="Registra un dispositivo IoT y genera su clave.")
    parser.add_argument("sensor_id", help="Identificador único, por ejemplo ESP32-01")
    parser.add_argument("--permisos", nargs="*", choices=PERMISOS, default=[], metavar="PERMISO",
                        help="Permisos del dispositivo: " + ", ".join(PERMISOS))
    parser.add_argument("--inactivo", action="store_true", help="Registrar el dispositivo como inactivo")
    parser.add_argument("--clave", help="Usar esta clave en lugar de generar una")
    parser.add_argument("--nueva-clave", action="store_true",
                        help="Cambiar la clave de un dispositivo que ya existe")
    args = parser.parse_args()

    if not 1 <= len(args.sensor_id) <= 50:
        parser.error("sensor_id debe tener entre 1 y 50 caracteres")
    if args.clave is not None and not 1 <= len(args.clave) <= 256:
        parser.error("la clave debe tener entre 1 y 256 caracteres")
    clave = args.clave or secrets.token_urlsafe(24)

    with SesionLocal() as db:
        sensor = buscar_sensor(db, args.sensor_id)
        if args.nueva_clave:
            if sensor is None:
                print(f"El dispositivo {args.sensor_id} no existe.", file=sys.stderr)
                return 1
            sensor.clave_hash = password_hash.hash(clave)
        elif sensor is not None:
            print(f"El dispositivo {args.sensor_id} ya existe. Use --nueva-clave para cambiar su clave.",
                  file=sys.stderr)
            return 1
        else:
            sensor = Sensor(sensor_id=args.sensor_id, clave_hash=password_hash.hash(clave),
                            activo=not args.inactivo, permisos=set(args.permisos),
                            created_at=ahora_utc())
            db.add(sensor)
        db.commit()
        print(f"Dispositivo: {sensor.sensor_id}")
        print(f"Estado:      {'activo' if sensor.activo else 'inactivo'}")
        print(f"Permisos:    {', '.join(sorted(sensor.permisos)) or '(ninguno)'}")
    print(f"Clave:       {clave}")
    print("Guarde la clave ahora: no se puede volver a consultar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
