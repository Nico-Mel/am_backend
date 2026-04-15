"""
Endpoints para la gestión de vehículos de los conductores.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, List

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.vehicle import VehicleCreate, VehicleResponse
from app.services import vehicle_service, profile_service

router = APIRouter(prefix="/vehicles", tags=["Vehículos"])

@router.post("/", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
async def register_vehicle(
    data: VehicleCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Registra un nuevo auto. Solo accesible para conductores."""
    # 1. Buscar el perfil de conductor del usuario actual
    driver = await profile_service.get_driver_by_user(db, current_user.id)
    if not driver:
        raise HTTPException(status_code=404, detail="Perfil de conductor no encontrado. Complete su perfil primero.")
    
    # 2. Crear el vehículo asignado a ese conductor
    return await vehicle_service.create_vehicle(db, driver.id, data)

@router.get("/", response_model=List[VehicleResponse])
async def list_my_vehicles(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Devuelve la lista de autos del conductor autenticado."""
    driver = await profile_service.get_driver_by_user(db, current_user.id)
    if not driver:
        return []
    
    return await vehicle_service.get_vehicles_by_driver(db, driver.id)