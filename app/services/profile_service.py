"""
Lógica de negocio para la gestión de Perfiles (1 a 1 con User).
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from uuid import UUID

from app.models.profiles import Driver, Mechanic, Workshop
from app.schemas.profiles import DriverCreate, MechanicCreate, WorkshopCreate

# === DRIVER ===
async def create_driver(db: AsyncSession, user_id: UUID, data: DriverCreate) -> Driver:
    db_driver = Driver(user_id=user_id, ci=data.ci, nit=data.nit)
    try:
        db.add(db_driver)
        await db.commit()
        await db.refresh(db_driver)
        return db_driver
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="El usuario ya tiene un perfil de conductor.")

async def get_driver_by_user(db: AsyncSession, user_id: UUID) -> Driver | None:
    stmt = select(Driver).where(Driver.user_id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

# === MECHANIC ===
async def create_mechanic(db: AsyncSession, user_id: UUID, data: MechanicCreate) -> Mechanic:
    db_mechanic = Mechanic(user_id=user_id, ci=data.ci)
    try:
        db.add(db_mechanic)
        await db.commit()
        await db.refresh(db_mechanic)
        return db_mechanic
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="El usuario ya tiene un perfil de mecánico.")

async def get_mechanic_by_user(db: AsyncSession, user_id: UUID) -> Mechanic | None:
    stmt = select(Mechanic).where(Mechanic.user_id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

# === WORKSHOP ===
async def create_workshop(db: AsyncSession, user_id: UUID, data: WorkshopCreate) -> Workshop:
    db_workshop = Workshop(
        user_id=user_id,
        nombre_taller=data.nombre_taller,
        direccion=data.direccion,
        latitud=data.latitud,
        longitud=data.longitud,
        hora_apertura=data.hora_apertura,
        hora_cierre=data.hora_cierre,
        qr_pago_url=data.qr_pago_url
    )
    try:
        db.add(db_workshop)
        await db.commit()
        await db.refresh(db_workshop)
        return db_workshop
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="El usuario ya tiene un perfil de taller.")