from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.services import Specialty
from app.models.profiles import Workshop, Mechanic
from app.schemas.profiles import MechanicResponse
from app.services import workshop_service
from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy.future import select
from uuid import UUID
from typing import List
from app.schemas.auth import UserCreate
from app.services.auth_service import create_user
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/workshops", tags=["Gestión de Taller"])

@router.get("/me/mechanics")
async def list_my_mechanics(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Ruta exclusiva para el Manager: Lista a todo su personal técnico con sus especialidades."""
    
    # 1. Buscar el taller del manager
    stmt_workshop = select(Workshop).where(Workshop.user_id == current_user.id)
    workshop = (await db.execute(stmt_workshop)).scalar_one_or_none()
    
    if not workshop:
        raise HTTPException(status_code=404, detail="No tienes un taller registrado.")
    
    # 2. Obtener mecánicos con sus especialidades Y su información de usuario
    stmt_mechanics = (
        select(Mechanic)
        .options(
            joinedload(Mechanic.user),          # <--- ¡Trae el nombre y email!
            selectinload(Mechanic.specialties)  # <--- ¡Trae los objetos de especialidad!
        )
        .where(Mechanic.workshop_id == workshop.id)
    )
    result_mechanics = await db.execute(stmt_mechanics)
    mecanicos_db = result_mechanics.scalars().all()
    
    # 3. Mapeo Manual: Convertimos los objetos complejos en diccionarios simples para el Front
    respuesta = []
    for m in mecanicos_db:
        respuesta.append({
            "id": m.id,
            "user_id": m.user_id,
            "workshop_id": m.workshop_id,
            "ci": m.ci,
            "is_disponible": m.is_disponible,
            "avg_rating": m.avg_rating,
            "nombre": m.user.nombre if m.user else f"Mecánico {m.ci}", # Extraemos el nombre del User
            "email": m.user.email if m.user else "",                   # Extraemos el email
            "specialties": [esp.nombre for esp in m.specialties]       # Convertimos los objetos a textos
        })
        
    return respuesta

class HireMechanicRequest(BaseModel):
    email: EmailStr
    password: str
    nombre: str
    ci: str
    specialty_ids: List[UUID] = [] # <--- AHORA SÍ PEDIMOS LAS ESPECIALIDADES

@router.post("/me/mechanics", status_code=status.HTTP_201_CREATED)
async def hire_mechanic(
    data: HireMechanicRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """El Manager registra un mecánico y le asigna especialidades."""
    stmt = select(Workshop).where(Workshop.user_id == current_user.id)
    workshop_db = (await db.execute(stmt)).scalar_one_or_none()
    if not workshop_db:
        raise HTTPException(status_code=400, detail="Debes crear tu perfil de taller primero.")

    nuevo_usuario = await create_user(
        db=db, email=data.email, password=data.password, nombre=data.nombre, role_nombre="mechanic"
    )

    nuevo_perfil = Mechanic(user_id=nuevo_usuario.id, ci=data.ci, workshop_id=workshop_db.id, is_disponible=True)
    
    # ¡LA MAGIA! Buscamos las especialidades por ID y se las pegamos al mecánico
    if data.specialty_ids:
        stmt_esps = select(Specialty).where(Specialty.id.in_(data.specialty_ids))
        esps_db = (await db.execute(stmt_esps)).scalars().all()
        nuevo_perfil.specialties.extend(esps_db)

    db.add(nuevo_perfil)
    await db.commit()
    
    return {"message": f"Mecánico {data.nombre} contratado exitosamente."}