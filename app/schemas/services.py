from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from uuid import UUID

# === SCHEMAS PARA ESPECIALIDADES (Lo que sabe hacer el mecánico) ===
class SpecialtyBase(BaseModel):
    nombre: str = Field(..., max_length=100, description="Rama general de la mecánica (Ej: Gomería, Electricidad, Chaperío)")
    descripcion: Optional[str] = Field(None, description="Detalles adicionales sobre esta especialidad")
    is_active: bool = Field(True, description="Indica si esta especialidad está disponible en el sistema")

class SpecialtyCreate(SpecialtyBase):
    """Datos para registrar una nueva especialidad en el catálogo del sistema."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "nombre": "Gomería",
                "descripcion": "Reparación, parchado y cambio de llantas.",
                "is_active": True
            }
        }
    )

class SpecialtyResponse(SpecialtyBase):
    """Respuesta de la API al consultar una especialidad."""
    id: UUID
    model_config = ConfigDict(from_attributes=True)


# === SCHEMAS PARA CATEGORÍAS DE SERVICIO (El problema específico) ===
class ServiceCategoryBase(BaseModel):
    nombre: str = Field(..., max_length=100, description="Problema específico detectado (Ej: Llanta sin aire, Batería muerta)")
    descripcion: Optional[str] = Field(None, description="Descripción para el usuario o conductor")
    costo_estm_min: Optional[float] = Field(None, description="Costo mínimo sugerido en Bs.")
    costo_estm_max: Optional[float] = Field(None, description="Costo máximo sugerido en Bs.")
    is_active: bool = Field(True, description="Indica si esta categoría de problema está habilitada")

class ServiceCategoryCreate(ServiceCategoryBase):
    """Datos para registrar un nuevo tipo de problema en el sistema."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "nombre": "Llanta sin aire",
                "descripcion": "El vehículo presenta una llanta pinchada o desinflada.",
                "costo_estm_min": 30.0,
                "costo_estm_max": 50.0,
                "is_active": True
            }
        }
    )

class ServiceCategoryResponse(ServiceCategoryBase):
    """Respuesta de la API al consultar una categoría de problema."""
    id: UUID
    model_config = ConfigDict(from_attributes=True)