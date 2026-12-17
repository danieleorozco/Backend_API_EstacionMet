"""POST /api/auth/token: emite el JWT de un dispositivo."""
from urllib.parse import parse_qs

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from app.db import SesionDB
from app.esquemas import CredencialesDispositivo, Mensaje, Token
from app.seguridad import autenticar, emitir_token

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])

FORMULARIO = {"type": "object", "required": ["username", "password"], "properties": {
    "username": {"type": "string", "description": "sensor_id del dispositivo"},
    "password": {"type": "string", "format": "password", "description": "Clave del dispositivo"},
}}


@router.post("/token", response_model=Token,
             summary="Obtener un JWT con el sensor_id y la clave del dispositivo",
             responses={401: {"model": Mensaje, "description": "Credenciales incorrectas o dispositivo inactivo"},
                        415: {"model": Mensaje, "description": "El cuerpo no es JSON ni formulario"},
                        422: {"model": Mensaje, "description": "Faltan campos o no son válidos"}},
             openapi_extra={"requestBody": {"required": True, "content": {
                 "application/json": {"schema": CredencialesDispositivo.model_json_schema(),
                                      "example": {"sensor_id": "ESP32-01", "clave": "clave del dispositivo"}},
                 "application/x-www-form-urlencoded": {"schema": FORMULARIO},
             }}})
async def obtener_token(request: Request, response: Response, db: SesionDB):
    """Recibe JSON. Authorize también puede enviar el sensor_id como username en un formulario.

    Los permisos del token salen del registro del dispositivo en la base de datos: cualquier
    permiso enviado por el cliente se rechaza (JSON) o se ignora (formulario).
    """
    tipo = request.headers.get("content-type", "").split(";")[0].lower().strip()
    try:
        if tipo == "application/json":
            datos = await request.json()
        elif tipo == "application/x-www-form-urlencoded":
            form = parse_qs((await request.body()).decode(), max_num_fields=16)
            datos = {"sensor_id": form["username"][0], "clave": form["password"][0]}
        else:
            raise HTTPException(415, "Use JSON o formulario de autorización")
        cred = CredencialesDispositivo.model_validate(datos)
    except (ValueError, KeyError):
        raise HTTPException(422, "Revise el sensor_id y la clave enviados") from None

    sensor = await run_in_threadpool(autenticar, db, cred.sensor_id, cred.clave.get_secret_value())
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return emitir_token(sensor)
