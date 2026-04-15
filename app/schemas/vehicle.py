"""
Schemas para la validación de datos de Vehículos.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class VehicleCreate(BaseModel):
    """Datos esperados para registrar un nuevo vehículo."""
    placa: str = Field(..., max_length=20)
    marca: str = Field(..., max_length=50)
    modelo: str = Field(..., max_length=50)
    anio: Optional[int] = None
    color: Optional[str] = Field(None, max_length=30)
    is_principal: bool = Field(default=True)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "placa": "ABC-1234",
                "marca": "Toyota",
                "modelo": "Corolla",
                "anio": 2018,
                "color": "Rojo",
                "is_principal": True
            }
        }
    )


class VehicleResponse(BaseModel):
    """Datos que se devuelven al consultar un vehículo."""
    id: UUID
    driver_id: UUID
    placa: str
    marca: str
    modelo: str
    anio: Optional[int] = None
    color: Optional[str] = None
    is_principal: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)