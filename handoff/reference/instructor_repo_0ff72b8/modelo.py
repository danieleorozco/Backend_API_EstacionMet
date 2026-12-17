from pydantic import BaseModel, ConfigDict, Field


class DatosSensor(BaseModel):
    __tablename__ = "datos_sensor"
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    temp: float | None = None
    presion: float | None = None
    humedad: float | None = None
    id_sensor: int | None = Field(None, ge=-32768, le=32767)
