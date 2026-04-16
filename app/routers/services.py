"""
Endpoints para la gestión del Catálogo de Servicios (Categorías y Especialidades).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Annotated, List
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.services import Specialty, ServiceCategory
from app.schemas.services import SpecialtyCreate, SpecialtyResponse, ServiceCategoryCreate, ServiceCategoryResponse
from app.services import services_logic  # El archivo de la lógica que creamos antes

router = APIRouter(prefix="/catalog", tags=["Catálogo de IA y Emparejamiento"])

# --- RUTAS DE ESPECIALIDADES ---

@router.post("/specialties", response_model=SpecialtyResponse, status_code=status.HTTP_201_CREATED)
async def create_specialty(
    data: SpecialtyCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["admin"]))], # Solo el admin crea el catálogo base
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Crea una nueva rama de especialidad (Ej: Gomería). Solo Administradores."""
    # Como lo armamos rápido en el paso anterior, aquí te dejo la llamada directa.
    # Si quieres encapsular esto en services_logic, es hacer un db.add() simple.
    from app.models.services import Specialty
    db_specialty = Specialty(**data.model_dump())
    db.add(db_specialty)
    await db.commit()
    await db.refresh(db_specialty)
    return db_specialty

# --- RUTAS DE CATEGORÍAS (PROBLEMAS) ---

@router.post("/categories", response_model=ServiceCategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: ServiceCategoryCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Crea un problema específico para la detección de IA (Ej: Llanta sin aire)."""
    return await services_logic.create_category(db, data)

@router.get("/categories", response_model=List[ServiceCategoryResponse])
async def get_categories(db: Annotated[AsyncSession, Depends(get_db)]):
    """Lista todos los problemas categorizados en el sistema."""
    return await services_logic.get_all_categories(db)

# --- RUTA DE EMPAREJAMIENTO (MECÁNICO + ESPECIALIDAD) ---

@router.post("/mechanics/{mechanic_id}/specialties/{specialty_id}", status_code=status.HTTP_200_OK)
async def assign_specialty(
    mechanic_id: UUID,
    specialty_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Asocia un mecánico con una especialidad técnica. 
    Es el paso previo necesario para que el Cerebro de Emparejamiento funcione.
    """
    result = await services_logic.assign_specialty_to_mechanic(db, mechanic_id, specialty_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mecánico o Especialidad no encontrados."
        )
    return {"message": "Especialidad asignada exitosamente al mecánico."}

@router.get("/specialties", response_model=List[SpecialtyResponse])
async def get_specialties(db: Annotated[AsyncSession, Depends(get_db)]):
    """Lista todas las especialidades (ramas generales) disponibles en el sistema."""
    result = await db.execute(select(Specialty).where(Specialty.is_active == True))
    return result.scalars().all()