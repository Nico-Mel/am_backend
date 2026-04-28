from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from uuid import UUID
from datetime import datetime

class OfferCreate(BaseModel):
    """Lo que el mecánico teclea en su app para ofertar."""
    precio_ofertado: float = Field(..., gt=0, description="Precio en Bs.")
    tiempo_llegada_minutos: Optional[int] = Field(None, description="En cuánto tiempo llega")

class OfferResponse(BaseModel):
    """Lo que el conductor ve en su pantalla para elegir."""
    id: UUID
    request_id: UUID
    mechanic_id: UUID
    precio_ofertado: float
    tiempo_llegada_minutos: Optional[int] = None
    estado: str
    created_at: datetime
    mechanic_nombre: str = "Mecánico"
    mechanic_avg_rating: float = 0.0
    
class Config:
        from_attributes = True