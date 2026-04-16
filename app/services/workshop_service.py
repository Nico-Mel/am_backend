from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status
from uuid import UUID

from app.models.profiles import Driver, Mechanic, Workshop

async def get_my_workshop_mechanics(db: AsyncSession, owner_id: UUID):
    """
    Obtiene todos los mecánicos que pertenecen al taller del usuario actual.
    """
    # 1. Primero buscamos el taller que le pertenece al usuario logueado
    stmt_workshop = select(Workshop).where(Workshop.user_id == owner_id)
    result_workshop = await db.execute(stmt_workshop)
    workshop = result_workshop.scalar_one_or_none()
    
    if not workshop:
        raise HTTPException(status_code=404, detail="No tienes un taller registrado.")
    
    # 2. Buscamos los mecánicos cuyo workshop_id coincida
    # Usamos selectinload para traer sus especialidades de una vez
    stmt_mechanics = (
        select(Mechanic)
        .options(selectinload(Mechanic.specialties))
        .where(Mechanic.workshop_id == workshop.id)
    )
    result_mechanics = await db.execute(stmt_mechanics)
    return result_mechanics.scalars().all()