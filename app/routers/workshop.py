from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.profiles import MechanicResponse
from app.services import workshop_service
from typing import List

router = APIRouter(prefix="/workshops", tags=["Gestión de Taller"])

@router.get("/me/mechanics", response_model=List[MechanicResponse])
async def list_my_mechanics(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Ruta exclusiva para el Manager: Lista a todo su personal técnico."""
    return await workshop_service.get_my_workshop_mechanics(db, current_user.id)