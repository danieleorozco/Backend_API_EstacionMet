from fastapi import FastAPI

from app.rutas import auth, lecturas

app = FastAPI(title="BIU | Estación Meteorológica", version="1.0.0",
              description="API local con FastAPI y MySQL para registrar, consultar y corregir las "
                          "mediciones de la estación meteorológica de la Universidad de Ibagué. "
                          "Cada dispositivo IoT se autentica con su sensor_id y su clave, y recibe "
                          "un JWT con los permisos de su registro: lecturas:crear, lecturas:leer y "
                          "lecturas:actualizar.")


@app.get("/")
def estado():
    return {"estado": "API iniciada", "docs": "/docs"}


app.include_router(auth.router)
app.include_router(lecturas.router)
