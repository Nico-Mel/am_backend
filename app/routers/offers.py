from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Annotated, List
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.service_request import ServiceOffer, ServiceRequest
from app.services.profile_service import get_mechanic_by_user
from app.schemas.offers import OfferCreate, OfferResponse

router = APIRouter(prefix="/service-requests", tags=["Modelo InDrive (Ofertas)"])

@router.post("/{request_id}/offers", response_model=OfferResponse, status_code=status.HTTP_201_CREATED)
async def create_offer(
    request_id: UUID,
    data: OfferCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """El Mecánico lanza una oferta a un pedido de auxilio pendiente."""
    mechanic_profile = await get_mechanic_by_user(db, current_user.id)
    
    # Validar que el pedido exista y siga pendiente
    request_db = await db.get(ServiceRequest, request_id)
    if not request_db or request_db.estado != "pendiente":
        raise HTTPException(status_code=400, detail="El pedido no existe o ya no acepta ofertas.")

    nueva_oferta = ServiceOffer(
        request_id=request_id,
        mechanic_id=mechanic_profile.id,
        precio_ofertado=data.precio_ofertado,
        tiempo_llegada_minutos=data.tiempo_llegada_minutos
    )
    db.add(nueva_oferta)
    await db.commit()
    await db.refresh(nueva_oferta)
    return nueva_oferta


@router.get("/{request_id}/offers", response_model=List[OfferResponse])
async def get_offers_for_request(
    request_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """El Conductor mira su app para ver todas las ofertas que le han llegado."""
    stmt = select(ServiceOffer).where(ServiceOffer.request_id == request_id).where(ServiceOffer.estado == "pendiente")
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/{request_id}/offers/{offer_id}/accept")
async def accept_offer(
    request_id: UUID,
    offer_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """El Conductor hace clic en 'Aceptar a este mecánico'."""
    # 1. Buscamos la oferta
    oferta = await db.get(ServiceOffer, offer_id)
    if not oferta or oferta.request_id != request_id:
         raise HTTPException(status_code=404, detail="Oferta no encontrada.")

    # 2. Buscamos el pedido
    pedido = await db.get(ServiceRequest, request_id)
    
    # 3. La Magia del Emparejamiento Definitivo
    oferta.estado = "aceptada"
    pedido.estado = "asignado"
    pedido.mechanic_id = oferta.mechanic_id # ¡El pedido ahora es de este mecánico!
    pedido.costo_estimado = oferta.precio_ofertado # Guardamos el precio pactado
    
    # Opcional: Rechazar automáticamente todas las demás ofertas de este request
    stmt = select(ServiceOffer).where(ServiceOffer.request_id == request_id).where(ServiceOffer.id != offer_id)
    otras_ofertas = await db.execute(stmt)
    for otra in otras_ofertas.scalars().all():
        otra.estado = "rechazada"

    await db.commit()
    return {"message": "¡Oferta aceptada! El mecánico va en camino."}