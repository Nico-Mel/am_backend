"""
Lógica de negocio para Vehículos (1 a Muchos con Driver).
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from uuid import UUID

from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleCreate

async def create_vehicle(db: AsyncSession, driver_id: UUID, data: VehicleCreate) -> Vehicle:
    """Registra un nuevo vehículo para un conductor específico."""
    db_vehicle = Vehicle(
        driver_id=driver_id,
        placa=data.placa,
        marca=data.marca,
        modelo=data.modelo,
        anio=data.anio,
        color=data.color,
        is_principal=data.is_principal
    )
    db.add(db_vehicle)
    await db.commit()
    await db.refresh(db_vehicle)
    return db_vehicle

async def get_vehicles_by_driver(db: AsyncSession, driver_id: UUID) -> list[Vehicle]:
    """Obtiene todos los vehículos de un conductor."""
    stmt = select(Vehicle).where(Vehicle.driver_id == driver_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())