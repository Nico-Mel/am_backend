from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from fastapi import HTTPException, status
from uuid import UUID

from app.models.satelites import Payment, Rating
from app.models.service_request import ServiceRequest
from app.models.profiles import Mechanic
from app.schemas.satellites import PaymentCreate, RatingCreate

# --- LÓGICA DE PAGOS ---
async def create_payment(db: AsyncSession, request_id: UUID, data: PaymentCreate) -> Payment:
    # 1. Validar que la solicitud existe y está asignada/en curso
    req_db = await db.get(ServiceRequest, request_id)
    if not req_db:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")
    
    # 2. Crear el pago
    nuevo_pago = Payment(
        request_id=request_id,
        monto=data.monto,
        metodo_pago=data.metodo_pago,
        comprobante_url=data.comprobante_url,
        estado_pago="pagado"  # Asumimos que si manda el request, ya pagó
    )
    
    # 3. Cambiar el estado del auxilio a completado
    req_db.estado = "completado"
    
    db.add(nuevo_pago)
    await db.commit()
    await db.refresh(nuevo_pago)
    return nuevo_pago

# --- LÓGICA DE RATINGS Y PROMEDIOS ---
async def create_rating_and_update_mechanic(
    db: AsyncSession, 
    request_id: UUID, 
    driver_id: UUID, 
    data: RatingCreate
) -> Rating:
    # 1. Obtener la solicitud para saber a qué mecánico calificar
    req_db = await db.get(ServiceRequest, request_id)
    if not req_db or not req_db.mechanic_id:
        raise HTTPException(status_code=400, detail="No hay un mecánico asignado para calificar.")
    
    if req_db.estado != "completado":
        raise HTTPException(status_code=400, detail="Solo puedes calificar servicios completados.")

    # 2. Crear el Rating
    nuevo_rating = Rating(
        request_id=request_id,
        driver_id=driver_id,
        mechanic_id=req_db.mechanic_id,
        puntuacion=data.puntuacion,
        comment=data.comment
    )
    db.add(nuevo_rating)
    await db.flush() # Guardamos temporalmente para que la BD lo cuente en el promedio

    # 3. Recalcular el promedio del mecánico (La magia matemática)
    # Le decimos a SQL que sume y divida todas las estrellas de este mecánico
    stmt = select(func.avg(Rating.puntuacion)).where(Rating.mechanic_id == req_db.mechanic_id)
    resultado = await db.execute(stmt)
    nuevo_promedio = resultado.scalar() # Esto nos da un float (ej: 4.5)

    # 4. Actualizar el perfil del mecánico
    mecanico_db = await db.get(Mechanic, req_db.mechanic_id)
    if mecanico_db:
        # Redondeamos a 1 decimal
        mecanico_db.avg_rating = round(nuevo_promedio or 0.0, 1)

    # 5. Guardar todo definitivamente
    await db.commit()
    await db.refresh(nuevo_rating)
    return nuevo_rating