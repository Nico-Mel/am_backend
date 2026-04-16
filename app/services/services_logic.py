from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from uuid import UUID
from app.models.services import ServiceCategory, Specialty
from app.schemas.services import ServiceCategoryCreate
from app.models.profiles import Mechanic

# --- Lógica de Categorías ---
async def create_category(db: AsyncSession, data: ServiceCategoryCreate):
    db_cat = ServiceCategory(**data.model_dump())
    db.add(db_cat)
    await db.commit()
    await db.refresh(db_cat)
    return db_cat

async def get_all_categories(db: AsyncSession):
    result = await db.execute(select(ServiceCategory).where(ServiceCategory.is_active == True))
    return result.scalars().all()

# --- Lógica de Especialidades y Emparejamiento ---
async def assign_specialty_to_mechanic(db: AsyncSession, mechanic_id: UUID, specialty_id: UUID):
    """Asocia un mecánico con una especialidad técnica."""
    # Buscamos al mecánico con sus especialidades ya cargadas
    stmt = select(Mechanic).options(selectinload(Mechanic.specialties)).where(Mechanic.id == mechanic_id)
    result = await db.execute(stmt)
    db_mechanic = result.scalar_one_or_none()
    
    # Buscamos la especialidad
    db_specialty = await db.get(Specialty, specialty_id)
    
    if db_mechanic and db_specialty:
        db_mechanic.specialties.append(db_specialty)
        await db.commit()
        return db_mechanic
    return None

async def get_mechanics_by_specialty(db: AsyncSession, specialty_name: str):
    """
    Este es el 'Cerebro': Busca mecánicos que tengan una especialidad específica.
    """
    stmt = (
        select(Mechanic)
        .join(Mechanic.specialties)
        .where(Specialty.nombre.ilike(f"%{specialty_name}%"))
        .where(Mechanic.is_disponible == True)
    )
    result = await db.execute(stmt)
    return result.scalars().all()