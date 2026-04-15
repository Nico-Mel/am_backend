"""
Schemas para la validación de datos de Perfiles (Driver, Mechanic, Workshop).
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from uuid import UUID
from datetime import time


# === SCHEMAS PARA DRIVER ===
class DriverCreate(BaseModel):
    """Datos esperados al completar el perfil de un conductor."""
    ci: Optional[str] = Field(None, max_length=20)
    nit: Optional[str] = Field(None, max_length=20)

class DriverResponse(BaseModel):
    """Datos que se devuelven al consultar un conductor."""
    id: UUID
    user_id: UUID
    ci: Optional[str] = None
    nit: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


# === SCHEMAS PARA MECHANIC ===
class MechanicCreate(BaseModel):
    """Datos esperados al completar el perfil de un mecánico."""
    ci: str = Field(..., max_length=20)

class MechanicResponse(BaseModel):
    """Datos que se devuelven al consultar un mecánico."""
    id: UUID
    user_id: UUID
    ci: str
    avg_rating: float
    comp_works: int
    is_disponible: bool
    
    model_config = ConfigDict(from_attributes=True)


# === SCHEMAS PARA WORKSHOP ===
class WorkshopCreate(BaseModel):
    """Datos esperados al completar el perfil de un taller."""
    nombre_taller: str = Field(..., max_length=100)
    direccion: Optional[str] = Field(None, max_length=255)
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    hora_apertura: Optional[time] = None
    hora_cierre: Optional[time] = None
    qr_pago_url: Optional[str] = Field(None, max_length=255)

class WorkshopResponse(BaseModel):
    """Datos que se devuelven al consultar un taller."""
    id: UUID
    user_id: UUID
    nombre_taller: str
    direccion: Optional[str] = None
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    hora_apertura: Optional[time] = None
    hora_cierre: Optional[time] = None
    qr_pago_url: Optional[str] = None
    avg_rating: float
    
    model_config = ConfigDict(from_attributes=True)