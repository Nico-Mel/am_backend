"""
Schemas de Pydantic v2 para validación de requests/responses en autenticación.
"""

from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List
from uuid import UUID
from datetime import datetime  # <- IMPORTANTE para arreglar el error de fechas

from enum import Enum

class RoleName(str, Enum):
    driver = "driver"
    mechanic = "mechanic"
    manager = "manager"
    admin = "admin"

class PermissionResponse(BaseModel):
    """Permiso serializado para responses."""
    id: UUID
    module: str
    accion: str
    
    model_config = ConfigDict(from_attributes=True)


class RoleResponse(BaseModel):
    """Rol serializado con sus permisos."""
    id: UUID
    nombre: str
    descripcion: Optional[str] = None
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    """Schema para registrar nuevo usuario."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=255)
    nombre: str = Field(min_length=1, max_length=255)
    telefono: Optional[str] = Field(None, max_length=20)
    foto_url: Optional[str] = None  # <- Añadido
    role_nombre: RoleName = Field(default=RoleName.driver)    

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "usuario@example.com",
                "password": "password123456",
                "nombre": "Juan Perez",
                "telefono": "+59176588249",
                "role_nombre": "driver",
            }
        }
    )


class UserLogin(BaseModel):
    """Schema para login."""
    email: EmailStr
    password: str
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "usuario@example.com",
                "password": "password123456",
            }
        }
    )


class UserResponse(BaseModel):
    """Usuario serializado para responses (sin password_hash)."""
    id: UUID
    email: str
    nombre: str
    telefono: Optional[str] = None
    foto_url: Optional[str] = None  # <- Añadido
    is_active: bool
    role: RoleResponse
    
    # SOLUCIÓN AL ERROR DE VALIDACIÓN: Pydantic espera datetime, no str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    """Response del endpoint /auth/login."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "email": "usuario@example.com",
                    "nombre": "Juan Perez",
                    "telefono": "+591234567890",
                    "is_active": True,
                    "role": {
                        "id": "550e8400-e29b-41d4-a716-446655440001",
                        "nombre": "conductor",
                        "descripcion": "Conductor de vehículos",
                        "is_active": True,
                        "permissions": [],
                    },
                    "created_at": "2024-01-15T10:30:00+00:00",
                    "updated_at": "2024-01-15T10:30:00+00:00",
                },
            }
        }
    )

class TokenData(BaseModel):
    """Payload decodificado del JWT (sin campos sensibles)."""
    user_id: UUID
    email: str
    role_nombre: str
    permissions: List[str] = []