from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from fastapi import HTTPException, status
from uuid import UUID

from app.models.satelites import Payment, Rating
from app.models.service_request import ServiceRequest
from app.models.profiles import Mechanic, Workshop  # <--- IMPORTAMOS WORKSHOP AQUÍ
from app.schemas.satellites import PaymentCreate, RatingCreate

# --- LÓGICA DE PAGOS ---
async def create_payment(db: AsyncSession, request_id: UUID, data: PaymentCreate) -> Payment:
    # 1. Validar que la solicitud existe
    req_db = await db.get(ServiceRequest, request_id)
    if not req_db:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")
    
    if req_db.estado != "por_pagar":
        raise HTTPException(status_code=400, detail="La solicitud no está pendiente de pago.")
        
    # 2. SEGURIDAD: Usamos el costo_final de la base de datos, ¡no el que manda el front!
    monto_a_cobrar = req_db.costo_final or 0.0

    # 3. Crear el pago
    nuevo_pago = Payment(
        request_id=request_id,
        monto=monto_a_cobrar, # <--- Usamos el seguro
        metodo_pago=data.metodo_pago, # QR o Efectivo
        comprobante_url=data.comprobante_url,
        estado_pago="pagado"
    )
    
    # 4. Cambiar el estado del auxilio a completado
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

    # 3. Recalcular el promedio del mecánico
    stmt = select(func.avg(Rating.puntuacion)).where(Rating.mechanic_id == req_db.mechanic_id)
    resultado = await db.execute(stmt)
    nuevo_promedio = resultado.scalar() 

    # 4. Actualizar el perfil del mecánico
    mecanico_db = await db.get(Mechanic, req_db.mechanic_id)
    if mecanico_db:
        mecanico_db.avg_rating = round(nuevo_promedio or 0.0, 1)

    # ==========================================
    # 5. ¡AQUÍ ESTÁ LO NUEVO! EL RATING DEL TALLER
    # ==========================================
    if mecanico_db and mecanico_db.workshop_id:
        # Promediamos las estrellas de todos los mecánicos de ese taller
        stmt_ws_avg = select(func.avg(Mechanic.avg_rating)).where(
            Mechanic.workshop_id == mecanico_db.workshop_id,
            Mechanic.avg_rating > 0 
        )
        ws_avg = await db.execute(stmt_ws_avg)
        nuevo_ws_promedio = ws_avg.scalar() or 0.0

        # Buscamos el taller y lo actualizamos
        stmt_ws = select(Workshop).where(Workshop.id == mecanico_db.workshop_id)
        ws_db = (await db.execute(stmt_ws)).scalar_one()
        ws_db.avg_rating = round(nuevo_ws_promedio, 2)

    # 6. Guardar todo definitivamente
    await db.commit()
    await db.refresh(nuevo_rating)
    return nuevo_rating