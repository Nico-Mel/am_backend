"""
Endpoints para la finalización del servicio (Pagos y Calificaciones).
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.satellites import PaymentCreate, PaymentResponse, RatingCreate, RatingResponse
from app.services import satellites_service as satellites_logic
from app.services.profile_service import get_driver_by_user

router = APIRouter(prefix="/service-requests", tags=["Cierre de Servicio (Pagos y Ratings)"])

@router.post("/{request_id}/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def pay_service(
    request_id: UUID,
    data: PaymentCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """El Conductor paga el servicio y este pasa a estado 'completado'."""
    return await satellites_logic.create_payment(db, request_id, data)


@router.post("/{request_id}/ratings", response_model=RatingResponse, status_code=status.HTTP_201_CREATED)
async def rate_mechanic(
    request_id: UUID,
    data: RatingCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    El Conductor califica al mecánico (1-5 estrellas). 
    Automáticamente recalcula el promedio general del mecánico.
    """
    driver_profile = await get_driver_by_user(db, current_user.id)
    return await satellites_logic.create_rating_and_update_mechanic(
        db=db, 
        request_id=request_id, 
        driver_id=driver_profile.id, 
        data=data
    )