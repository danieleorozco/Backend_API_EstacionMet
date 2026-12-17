import os
from datetime import datetime
from urllib.parse import urlsplit, parse_qs
from typing import Literal
from fastapi import Request, Response
from starlette.concurrency import run_in_threadpool

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, Field, SecretStr, create_model

from modelo import DatosSensor

load_dotenv()
url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
key = os.getenv("SUPABASE_KEY", "").strip()
parts = urlsplit(url)
if (parts.scheme != "https" or not parts.hostname or parts.path or parts.query
        or parts.fragment or parts.username or not key.startswith("sb_publishable_")
        or "REEMPLAZAR" in key):
    raise RuntimeError("Revise SUPABASE_URL y SUPABASE_KEY en .env. Use la clave publicable.")

app = FastAPI(title="BIU | Estación Meteorológica", version="1.0.0", description="API para consultar y registrar datos de la estación meteorológica de la Universidad de Ibagué.",)
http = httpx.Client(timeout=10, trust_env=False)


@app.get("/")
def estado():
    return {"estado": "API iniciada", "docs": "/docs"}


class Credenciales(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: SecretStr = Field(min_length=1, max_length=4096)


class Sesion(BaseModel):
    access_token: str = Field(min_length=1)
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


@app.post("/api/login", tags=["Autenticación"], response_model=Sesion,
          summary="Iniciar sesión con el correo y contraseña de Supabase",
          openapi_extra={"requestBody": {"required": True, "content": {
              "application/json": {"schema": Credenciales.model_json_schema(),
                                   "example": {"email": "usuario@example.com", "password": "tu contraseña"}}
          }}})
async def login(request: Request, response: Response):
    """Recibe JSON. Authorize también puede enviar el correo como username en un formulario."""
    tipo = request.headers.get("content-type", "").split(";")[0].lower().strip()
    try:
        if tipo == "application/json":
            datos = await request.json()
        elif tipo == "application/x-www-form-urlencoded":
            form = parse_qs((await request.body()).decode(), max_num_fields=16)
            datos = {"email": form["username"][0], "password": form["password"][0]}
        else:
            raise HTTPException(415, "Use JSON o formulario de autorización")
        cred = Credenciales.model_validate(datos)
    except (ValueError, KeyError):
        raise HTTPException(422, "Revise el correo y la contraseña enviados") from None

    try:
        r = await run_in_threadpool(
            http.post, url + "/auth/v1/token?grant_type=password",
            headers={"apikey": key},
            json={"email": cred.email.strip(), "password": cred.password.get_secret_value()}
        )
        if r.status_code == 429:
            raise HTTPException(429, "Espere antes de volver a intentarlo")
        if r.status_code in (400, 401, 403, 422):
            raise HTTPException(401, "No se pudo iniciar sesión. Revise sus credenciales y la confirmación del correo.")
        if not r.is_success:
            raise HTTPException(502, "Supabase Auth no disponible")
        sesion = Sesion.model_validate(r.json())
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "Respuesta de Supabase Auth no disponible") from None
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return sesion


oauth = OAuth2PasswordBearer(tokenUrl="api/login", auto_error=False,
                             description="En username ingrese su correo de Supabase.")


def token(jwt=Depends(oauth)):
    if not jwt or not jwt.isascii() or not jwt.isprintable():
        raise HTTPException(401, "Se requiere el JWT de Supabase Auth")
    return jwt


def crud_router(modelo):
    tabla = modelo.__tablename__
    router = APIRouter(prefix="/api/" + tabla, tags=[tabla])
    salida = create_model("Registro", __base__=modelo, id=(int, ...),
                          created_at=(datetime, ...))
    variables = {k: v.rebuild_annotation() for k, v in modelo.model_fields.items()
                 if k != "id_sensor"}
    Cambio = create_model("Cambio", __config__=modelo.model_config,
                           **{k: (v, ...) for k, v in variables.items()})
    Parcial = create_model("Parcial", __config__=modelo.model_config,
                            **{k: (v, None) for k, v in variables.items()})

    def pedir(metodo="GET", params=None, body=None, jwt=None):
        headers = {"apikey": key}
        if jwt:
            headers.update(Authorization="Bearer " + jwt, Prefer="return=representation")
        query = {"select": ",".join(salida.model_fields), **(params or {})}
        try:
            r = http.request(metodo, url + "/rest/v1/" + tabla, params=query,
                             json=body, headers=headers)
            if r.is_success:
                return r.json()
        except (httpx.HTTPError, ValueError):
            raise HTTPException(502, "No fue posible consultar Supabase")
        if r.status_code in (400, 401, 403, 409, 429):
            raise HTTPException(r.status_code, "Revise datos, credenciales y permisos de Supabase")
        raise HTTPException(502, "Revise la Data API y la tabla en Supabase")

    def uno(filas):
        if not filas:
            raise HTTPException(404, "Registro inexistente o sin autorización")
        return filas[0]

    @router.get("", response_model=list[salida])
    def listar(id_sensor: int | None = Query(None, ge=-32768, le=32767),
               limit: int = Query(20, ge=1, le=200), offset: int = Query(0, ge=0)):
        params = {"order": "created_at.desc,id.desc", "limit": limit, "offset": offset}
        if id_sensor is not None:
            params["id_sensor"] = f"eq.{id_sensor}"
        return pedir(params=params)

    @router.get("/{id}", response_model=salida)
    def consultar(id: int):
        return uno(pedir(params={"id": f"eq.{id}"}))

    @router.post("", response_model=salida, status_code=201)
    def crear(body: modelo, jwt=Depends(token)):
        return uno(pedir("POST", body=body.model_dump(), jwt=jwt))

    @router.put("/{id}", response_model=salida)
    def reemplazar(id: int, body: Cambio, jwt=Depends(token)):
        return uno(pedir("PATCH", {"id": f"eq.{id}"}, body.model_dump(), jwt))

    @router.patch("/{id}", response_model=salida)
    def modificar(id: int, body: Parcial, jwt=Depends(token)):
        if not body.model_fields_set:
            raise HTTPException(422, "Indique al menos un campo")
        return uno(pedir("PATCH", {"id": f"eq.{id}"}, body.model_dump(exclude_unset=True), jwt))

    @router.delete("/{id}", status_code=204)
    def eliminar(id: int, jwt=Depends(token)):
        uno(pedir("DELETE", {"id": f"eq.{id}"}, jwt=jwt))

    return router


app.include_router(crud_router(DatosSensor))
