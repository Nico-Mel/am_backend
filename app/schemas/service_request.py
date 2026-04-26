from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from uuid import UUID
from datetime import datetime

# === SCHEMAS PARA SERVICE REQUEST ===

class ServiceRequestCreate(BaseModel):
    """
    Datos que envía el frontend/móvil cuando el conductor pide auxilio.
    OJO: No pedimos el `driver_id` aquí porque eso lo sacaremos del Token JWT 
    por seguridad en el Router.
    """
    vehicle_id: UUID = Field(..., description="ID del vehículo accidentado")
    descripcion_text: str = Field(..., min_length=10, description="Descripción del problema")
    secundary_problem: Optional[str] = Field(None, description="Problemas adicionales si los hay")
    latitud: float = Field(..., description="Latitud de la ubicación actual")
    longitud: float = Field(..., description="Longitud de la ubicación actual")
    foto_url: Optional[str] = Field(None, description="URL de la foto subida al storage")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "vehicle_id": "123e4567-e89b-12d3-a456-426614174000",
                "descripcion_text": "El auto no arranca, hace un ruido de 'clac clac' al girar la llave.",
                "secundary_problem": "También noté que las luces están muy débiles.",
                "latitud": -17.7833, # Coordenadas de ejemplo (Santa Cruz)
                "longitud": -63.1821,
                "foto_url": "https://storage.miaws.com/auxilio/foto_motor.jpg"
            }
        }
    )

class ServiceRequestUpdate(BaseModel):
    """
    Datos para actualizar la solicitud (ej: cuando un mecánico la acepta, 
    cuando la IA procesa la foto, o cuando se define el costo).
    Todo es opcional porque depende del momento del flujo.
    """
    
    estado: Optional[str] = Field(None, description="Ej: pendiente, asignado, en_curso, completado, cancelado")
    mechanic_id: Optional[UUID] = None
    category_id: Optional[UUID] = None
    ia_tipo_danio: Optional[str] = None
    ia_parte_afectada: Optional[str] = None
    ia_confianza: Optional[float] = None
    costo_estimado: Optional[float] = None
    costo_final: Optional[float] = None

class ServiceRequestResponse(BaseModel):
    """
    Lo que devolveamos a la API al consultar una solicitud.
    """
    id: UUID
    driver_id: UUID
    vehicle_id: UUID
    mechanic_id: Optional[UUID] = None
    category_id: Optional[UUID] = None
    
    estado: str
    descripcion_text: str
    secundary_problem: Optional[str] = None
    
    latitud: float
    longitud: float
    foto_url: Optional[str] = None
    
    ia_tipo_danio: Optional[str] = None
    ia_parte_afectada: Optional[str] = None
    ia_confianza: Optional[float] = None
    
    costo_estimado: Optional[float] = None
    costo_final: Optional[float] = None
    
    acc_date: Optional[datetime] = None
    comp_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)