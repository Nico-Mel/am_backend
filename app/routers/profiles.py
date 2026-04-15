"""
Endpoints para la creación y consulta de perfiles.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.profiles import DriverCreate, DriverResponse, MechanicCreate, MechanicResponse, WorkshopCreate, WorkshopResponse
from app.services import profile_service

router = APIRouter(prefix="/profiles", tags=["Perfiles"])

@router.post("/driver", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
async def create_driver_profile(
    data: DriverCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Crea el perfil de conductor para el usuario autenticado."""
    return await profile_service.create_driver(db, current_user.id, data)

@router.post("/mechanic", response_model=MechanicResponse, status_code=status.HTTP_201_CREATED)
async def create_mechanic_profile(
    data: MechanicCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Crea el perfil de mecánico para el usuario autenticado."""
    return await profile_service.create_mechanic(db, current_user.id, data)

@router.post("/workshop", response_model=WorkshopResponse, status_code=status.HTTP_201_CREATED)
async def create_workshop_profile(
    data: WorkshopCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Crea el perfil de taller para el administrador del taller."""
    return await profile_service.create_workshop(db, current_user.id, data)