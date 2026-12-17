"""Rutas /api/lecturas. El dispositivo siempre se toma del JWT validado."""
from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Security
from sqlalchemy import Date, func, select

from app.db import SesionDB
from app.esquemas import Lectura, LecturaCorreccion, LecturaNueva, Mensaje, PromedioDiario
from app.modelos import DatoSensor, Sensor, ahora_utc
from app.seguridad import dispositivo_actual

router = APIRouter(prefix="/api/lecturas", tags=["Lecturas"])

PuedeCrear = Annotated[Sensor, Security(dispositivo_actual, scopes=["lecturas:crear"])]
PuedeLeer = Annotated[Sensor, Security(dispositivo_actual, scopes=["lecturas:leer"])]
PuedeActualizar = Annotated[Sensor, Security(dispositivo_actual, scopes=["lecturas:actualizar"])]

ERRORES = {
    401: "Token ausente, inválido o expirado, o dispositivo inactivo",
    403: "El dispositivo no tiene el permiso requerido",
    404: "Registro inexistente o de otro dispositivo",
}


def errores(*codigos: int) -> dict:
    return {codigo: {"model": Mensaje, "description": ERRORES[codigo]} for codigo in codigos}


def en_utc(fecha: datetime | None) -> datetime | None:
    """Una fecha sin zona se toma como UTC; una con zona se convierte a UTC."""
    if fecha is None:
        return None
    if fecha.tzinfo is None:
        return fecha.replace(tzinfo=timezone.utc)
    try:
        return fecha.astimezone(timezone.utc)
    except OverflowError:
        raise HTTPException(422, "Fecha fuera de rango") from None


@router.post("", response_model=Lectura, status_code=201, responses=errores(401, 403),
             summary="Guardar una medición (permiso lecturas:crear)")
def crear(body: LecturaNueva, sensor: PuedeCrear, db: SesionDB):
    dato = DatoSensor(sensor_id=sensor.sensor_id, temp=body.temp, humedad=body.humedad,
                      created_at=ahora_utc(), updated_at=None)
    db.add(dato)
    db.commit()
    db.refresh(dato)  # se responde con la fila tal como quedó guardada
    return dato


@router.get("", response_model=list[Lectura], responses=errores(401, 403),
            summary="Listar las mediciones propias (permiso lecturas:leer)")
def listar(sensor: PuedeLeer, db: SesionDB,
           desde: Annotated[datetime | None, Query(description="Fecha inicial, incluida. Sin zona se toma como UTC.")] = None,
           hasta: Annotated[datetime | None, Query(description="Fecha final, incluida. Sin zona se toma como UTC.")] = None,
           limit: Annotated[int, Query(ge=1, le=200)] = 20,
           offset: Annotated[int, Query(ge=0)] = 0):
    desde, hasta = en_utc(desde), en_utc(hasta)
    if desde and hasta and desde > hasta:
        raise HTTPException(422, "desde no puede ser posterior a hasta")
    consulta = select(DatoSensor).where(DatoSensor.sensor_id == sensor.sensor_id)
    if desde:
        consulta = consulta.where(DatoSensor.created_at >= desde)
    if hasta:
        consulta = consulta.where(DatoSensor.created_at <= hasta)
    consulta = consulta.order_by(DatoSensor.created_at.desc(), DatoSensor.id.desc())
    return db.scalars(consulta.limit(limit).offset(offset)).all()


@router.get("/ultima", response_model=Lectura, responses=errores(401, 403, 404),
            summary="Última medición del dispositivo (permiso lecturas:leer)")
def ultima(sensor: PuedeLeer, db: SesionDB):
    dato = db.scalar(select(DatoSensor).where(DatoSensor.sensor_id == sensor.sensor_id)
                     .order_by(DatoSensor.created_at.desc(), DatoSensor.id.desc()).limit(1))
    if dato is None:
        raise HTTPException(404, "El dispositivo no tiene lecturas")
    return dato


@router.get("/promedios", response_model=list[PromedioDiario], responses=errores(401, 403),
            summary="Promedios diarios de temperatura y humedad (permiso lecturas:leer)")
def promedios(sensor: PuedeLeer, db: SesionDB,
              desde: Annotated[date | None, Query(description="Primer día, incluido (UTC)")] = None,
              hasta: Annotated[date | None, Query(description="Último día, incluido (UTC)")] = None):
    if desde and hasta and desde > hasta:
        raise HTTPException(422, "desde no puede ser posterior a hasta")
    fecha = func.date(DatoSensor.created_at, type_=Date).label("fecha")
    consulta = select(fecha,
                      func.round(func.avg(DatoSensor.temp), 2).label("temp_promedio"),
                      func.round(func.avg(DatoSensor.humedad), 2).label("humedad_promedio"),
                      func.count().label("total_lecturas")
                      ).where(DatoSensor.sensor_id == sensor.sensor_id)
    if desde:
        consulta = consulta.where(DatoSensor.created_at >= datetime.combine(desde, time.min))
    if hasta and hasta < date.max:
        consulta = consulta.where(
            DatoSensor.created_at < datetime.combine(hasta + timedelta(days=1), time.min))
    filas = db.execute(consulta.group_by(fecha).order_by(fecha.desc())).mappings()
    return [PromedioDiario.model_validate(dict(fila)) for fila in filas]


@router.patch("/{id}", response_model=Lectura, responses=errores(401, 403, 404),
              summary="Corregir una medición propia (permiso lecturas:actualizar)")
def corregir(id: Annotated[int, Path(ge=1)], body: LecturaCorreccion, sensor: PuedeActualizar,
             db: SesionDB):
    if not body.model_fields_set:
        raise HTTPException(422, "Indique al menos un campo")
    dato = db.scalar(select(DatoSensor).where(DatoSensor.id == id,
                                              DatoSensor.sensor_id == sensor.sensor_id))
    if dato is None:
        raise HTTPException(404, "Lectura inexistente o de otro dispositivo")
    for campo, valor in body.model_dump(exclude_unset=True).items():
        setattr(dato, campo, valor)
    dato.updated_at = ahora_utc()
    db.commit()
    db.refresh(dato)
    return dato
