"""
Endpoints para la finalización del servicio (Pagos y Calificaciones).
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
from uuid import UUID
from datetime import datetime, timezone
from fastapi import HTTPException
from app.models.service_request import ServiceRequest
from app.models.satelites import Payment
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.satellites import PaymentCreate, PaymentResponse, RatingCreate, RatingResponse
from app.services import satellites_service as satellites_logic
from app.services.profile_service import get_driver_by_user

router = APIRouter(prefix="/service-requests", tags=["Cierre de Servicio (Pagos y Ratings)"])

# ¡ESTO ERA LO QUE FALTABA! El decorador de la ruta
@router.post("/{request_id}/payments", status_code=status.HTTP_201_CREATED)
async def create_payment(
    request_id: UUID,
    data: PaymentCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    # 1. Validar que la solicitud existe
    req_db = await db.get(ServiceRequest, request_id)
    if not req_db:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")
    
    # OPCIONAL: Validar que esté en estado 'por_pagar'
    if req_db.estado != "por_pagar":
        raise HTTPException(status_code=400, detail="La solicitud no está pendiente de pago.")

    # 2. Crear el pago
    nuevo_pago = Payment(
        request_id=request_id,
        monto=data.monto,
        metodo_pago=data.metodo_pago,
        comprobante_url=data.comprobante_url,
        estado_pago="pagado"
    )
    
    # 3. EL HACK DE LA HORA: .replace(tzinfo=None) evita el error 500 de PostgreSQL
    req_db.estado = "completado"
    req_db.comp_date = datetime.now(timezone.utc).replace(tzinfo=None) 
    
    db.add(nuevo_pago)
    await db.commit()
    await db.refresh(nuevo_pago)
    
    # Devolvemos un dict simple para evitar errores de validación de Pydantic por ahora
    return {"id": str(nuevo_pago.id), "message": "Pago registrado exitosamente."}

    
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