from pydantic import BaseModel, ConfigDict, Field, EmailStr
from typing import Optional, List
from uuid import UUID
from datetime import time

# === SCHEMAS PARA DRIVER ===
class DriverCreate(BaseModel):
    ci: Optional[str] = Field(None, max_length=20)
    nit: Optional[str] = Field(None, max_length=20)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ci": "1234567",
                "nit": "1234567014"
            }
        }
    )

class DriverResponse(BaseModel):
    id: UUID
    user_id: UUID
    ci: Optional[str] = None
    nit: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


# === SCHEMAS PARA MECHANIC ===
class MechanicCreate(BaseModel):
    ci: str = Field(..., max_length=20)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ci": "9876543"
            }
        }
    )

class MechanicResponse(BaseModel):
    id: UUID
    user_id: UUID
    ci: str
    avg_rating: float
    comp_works: int
    is_disponible: bool
    workshop_id: Optional[UUID] = None # Agregado por la relación que hicimos
    specialties: List = Field(default_factory=list, description="Especialidades del mecánico")
    model_config = ConfigDict(from_attributes=True)


# === SCHEMAS PARA WORKSHOP (¡EL COMBINADO!) ===
class WorkshopCreate(BaseModel):
    """Esquema combinado: Crea al Manager y a su Taller al mismo tiempo."""
    # Datos del dueño (User)
    email: EmailStr = Field(..., description="Correo del administrador del taller")
    password: str = Field(..., min_length=8)
    nombre_manager: str = Field(..., description="Nombre del dueño o administrador")
    
    # Datos del Taller (Workshop)
    nombre_taller: str = Field(..., max_length=100)
    direccion: Optional[str] = Field(None, max_length=255)
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    hora_apertura: Optional[time] = None
    hora_cierre: Optional[time] = None
    qr_pago_url: Optional[str] = Field(None, max_length=255)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "gerencia@tallerlosandes.com",
                "password": "adminpassword123",
                "nombre_manager": "Carlos Mendoza",
                "nombre_taller": "Taller Mecánico Los Andes",
                "direccion": "Av. Banzer 4to Anillo, Santa Cruz",
                "latitud": -17.7512,
                "longitud": -63.1734,
                "hora_apertura": "08:00:00",
                "hora_cierre": "18:00:00",
                "qr_pago_url": "https://storage.miaws.com/qr/taller_andes.jpg"
            }
        }
    )

class WorkshopResponse(BaseModel):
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

    # === SCHEMAS DE ACTUALIZACIÓN (PATCH) ===

class BaseProfileUpdate(BaseModel):
    """Campos base del Usuario que cualquiera puede actualizar."""
    nombre: Optional[str] = Field(None, max_length=100)
    telefono: Optional[str] = Field(None, max_length=20)
    foto_url: Optional[str] = Field(None, max_length=255)

class DriverUpdate(BaseProfileUpdate):
    ci: Optional[str] = Field(None, max_length=20)
    nit: Optional[str] = Field(None, max_length=20)

class MechanicUpdate(BaseProfileUpdate):
    ci: Optional[str] = Field(None, max_length=20)
    is_disponible: Optional[bool] = None

class WorkshopUpdate(BaseProfileUpdate):
    """Nota: 'nombre' del BaseProfileUpdate actualizará el nombre_manager."""
    nombre_taller: Optional[str] = Field(None, max_length=100)
    direccion: Optional[str] = Field(None, max_length=255)
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    hora_apertura: Optional[time] = None
    hora_cierre: Optional[time] = None
    qr_pago_url: Optional[str] = Field(None, max_length=255)