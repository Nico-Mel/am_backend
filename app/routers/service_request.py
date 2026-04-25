"""
Endpoints para la gestión de Solicitudes de Auxilio (Service Requests).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Annotated, List
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.service_request import ServiceRequestCreate, ServiceRequestResponse, ServiceRequestUpdate
from app.models.service_request import ServiceRequest
from app.models.services import ServiceCategory
from app.models.profiles import Mechanic
from app.services import service_request as request_service
from app.services.profile_service import get_driver_by_user

router = APIRouter(prefix="/service-requests", tags=["Solicitudes de Auxilio"])

@router.post("/", response_model=ServiceRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_request(
    data: ServiceRequestCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Crea una nueva solicitud de auxilio. Solo accesible para conductores.
    """
    # 1. Buscamos el perfil de conductor asociado a este usuario
    driver_profile = await get_driver_by_user(db, current_user.id)
    if not driver_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Debes completar tu perfil de conductor antes de pedir auxilio."
        )
    
    # 2. Creamos la solicitud usando el ID del perfil del conductor
    return await request_service.create_service_request(db, driver_profile.id, data)


@router.get("/me", response_model=List[ServiceRequestResponse])
async def get_my_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Obtiene el historial de auxilios pedidos por el conductor autenticado.
    """
    driver_profile = await get_driver_by_user(db, current_user.id)
    if not driver_profile:
        return [] # Si no tiene perfil, devolvemos lista vacía
        
    return await request_service.get_requests_by_driver(db, driver_profile.id)


@router.get("/pending", response_model=List[ServiceRequestResponse])
async def get_pending_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic", "manager", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Obtiene todas las solicitudes en estado 'pendiente'. 
    Solo los mecánicos y jefes de taller (o admins) pueden ver la bolsa de trabajo disponible.
    """
    return await request_service.get_pending_requests(db)

@router.get("/assigned", response_model=List[ServiceRequestResponse])
async def get_assigned_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Ruta exclusiva para el Mecánico. 
    Devuelve las solicitudes de auxilio donde él ha sido asignado para trabajar.
    """
    # 1. Obtenemos el perfil de mecánico del usuario actual
    stmt_mech = select(Mechanic).where(Mechanic.user_id == current_user.id)
    mechanic_db = (await db.execute(stmt_mech)).scalar_one_or_none()
    
    if not mechanic_db:
        raise HTTPException(status_code=404, detail="Perfil de mecánico no encontrado.")

    # 2. Buscamos los auxilios donde el mechanic_id coincida con él
    stmt = select(ServiceRequest).where(ServiceRequest.mechanic_id == mechanic_db.id)
    result = await db.execute(stmt)
    
    return result.scalars().all()

@router.patch("/{request_id}", response_model=ServiceRequestResponse)
async def update_request(
    request_id: UUID,
    data: ServiceRequestUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Actualiza el estado de una solicitud (ej: para asignarla a un mecánico).
    """
    return await request_service.update_service_request(db, request_id, data)

@router.get("/{request_id}/matches", response_model=list) # Puedes crear un schema especifico luego
async def get_matching_mechanics_for_request(
    request_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    El Cerebro: Dada una solicitud, mira su categoría, busca la especialidad, 
    y devuelve los mecánicos disponibles y capacitados.
    """
    # 1. Obtenemos la solicitud y verificamos que tenga categoría
    request_db = await db.get(ServiceRequest, request_id)
    if not request_db or not request_db.category_id:
        raise HTTPException(status_code=400, detail="La solicitud no existe o aún no tiene categoría asignada.")

    # 2. Obtenemos el nombre de la categoría (Ej: "Llanta sin aire")
    # Nota: En un sistema real más complejo, tendrías una tabla intermedia Categoría-Especialidad.
    # Por ahora, simularemos que buscamos mecánicos cuyas especialidades coincidan con palabras clave.
    category_db = await db.get(ServiceCategory, request_db.category_id)
    
    # 3. Buscamos mecánicos disponibles (is_disponible=True) que tengan especialidades
    stmt = (
        select(Mechanic)
        .join(Mechanic.specialties)
        .where(Mechanic.is_disponible == True)
        # Aquí iría tu lógica de filtro exacta. Por ejemplo, filtrar por la especialidad asociada.
    )
    result = await db.execute(stmt)
    mecanicos_aptos = result.scalars().all()
    
    return [{"id": m.id, "ci": m.ci, "rating": m.avg_rating} for m in mecanicos_aptos]