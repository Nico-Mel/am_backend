"""
Lógica de negocio asíncrona para la gestión de Solicitudes de Auxilio (Service Request).
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from uuid import UUID
from datetime import datetime, timezone

# Asumo que tu modelo se llama ServiceRequest y está en app.models.service_request
from app.models.service_request import ServiceRequest 
# Asegúrate de importar el modelo Vehicle si vas a validar que el vehículo existe y pertenece al conductor
# from app.models.vehicle import Vehicle 

from app.schemas.service_request import ServiceRequestCreate, ServiceRequestUpdate

async def create_service_request(
    db: AsyncSession, 
    driver_id: UUID, 
    data: ServiceRequestCreate
) -> ServiceRequest:
    """
    Crea una nueva solicitud de auxilio.
    Nota: Aquí podrías (y deberías) agregar una validación extra para asegurar 
    que el data.vehicle_id realmente le pertenece a este driver_id.
    """
    # TODO: Validar que el vehicle_id pertenece al driver_id
    
    new_request = ServiceRequest(
        driver_id=driver_id,
        vehicle_id=data.vehicle_id,
        descripcion_text=data.descripcion_text,
        secundary_problem=data.secundary_problem,
        latitud=data.latitud,
        longitud=data.longitud,
        foto_url=data.foto_url,
        estado="pendiente" # Nace por defecto en estado pendiente
    )
    
    try:
        db.add(new_request)
        await db.commit()
        await db.refresh(new_request)
        return new_request
    except IntegrityError as e:
        await db.rollback()
        # Esto saltaría si el vehicle_id o driver_id no existen en la BD
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Error al crear la solicitud. Verifica que el vehículo exista."
        )

async def get_requests_by_driver(db: AsyncSession, driver_id: UUID) -> list[ServiceRequest]:
    """
    Obtiene el historial de solicitudes de un conductor específico.
    """
    stmt = select(ServiceRequest).where(ServiceRequest.driver_id == driver_id).order_by(ServiceRequest.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())

async def get_pending_requests(db: AsyncSession) -> list[ServiceRequest]:
    """
    Obtiene todas las solicitudes en estado 'pendiente'.
    Ideal para mostrar a los mecánicos que buscan trabajo.
    """
    stmt = select(ServiceRequest).where(ServiceRequest.estado == "pendiente").order_by(ServiceRequest.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())

async def update_service_request(
    db: AsyncSession, 
    request_id: UUID, 
    data: ServiceRequestUpdate
) -> ServiceRequest:
    """
    Actualiza una solicitud existente.
    """
    stmt = select(ServiceRequest).where(ServiceRequest.id == request_id)
    result = await db.execute(stmt)
    db_request = result.scalar_one_or_none()

    if not db_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Solicitud de servicio no encontrada."
        )

    # Actualizamos solo los campos que vienen en el schema (no nulos)
    update_data = data.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(db_request, key, value)
        
# Logica especial: si el estado cambia a 'asignado', guardamos la fecha
        if key == "estado" and value == "asignado" and db_request.acc_date is None:
            db_request.acc_date = datetime.now(timezone.utc).replace(tzinfo=None) # <--- AQUÍ
            
        # Logica especial: el mecánico dice "Ya terminé", pasa a 'por_pagar' (o completado)
        elif key == "estado" and value in ["completado", "por_pagar"] and db_request.comp_date is None:
             db_request.comp_date = datetime.now(timezone.utc).replace(tzinfo=None) # <--- Y AQUÍ
    try:
        await db.commit()
        await db.refresh(db_request)
        return db_request
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Error al actualizar la solicitud: {str(e)}"
        )