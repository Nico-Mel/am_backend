from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.profiles import Workshop, Mechanic
from app.schemas.profiles import MechanicResponse
from app.services import workshop_service
from sqlalchemy.orm import joinedload
from sqlalchemy.future import select

from typing import List
from app.schemas.auth import UserCreate
from app.services.auth_service import create_user
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/workshops", tags=["Gestión de Taller"])

@router.get("/me/mechanics", response_model=List[MechanicResponse])
async def list_my_mechanics(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Ruta exclusiva para el Manager: Lista a todo su personal técnico."""
    return await workshop_service.get_my_workshop_mechanics(db, current_user.id)

class HireMechanicRequest(BaseModel):
    email: EmailStr
    password: str
    nombre: str
    ci: str

@router.post("/me/mechanics", status_code=status.HTTP_201_CREATED)
async def hire_mechanic(
    data: HireMechanicRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """El Manager registra un nuevo usuario mecánico y lo asigna a su taller automáticamente."""
    
    # 1. Verificamos que el manager tenga un taller
    stmt = select(Workshop).where(Workshop.user_id == current_user.id)
    workshop_db = (await db.execute(stmt)).scalar_one_or_none()
    if not workshop_db:
        raise HTTPException(status_code=400, detail="Debes crear tu perfil de taller primero.")

    # 2. Creamos al Usuario base con rol "mechanic" (reutilizamos tu función de auth)
    nuevo_usuario = await create_user(
        db=db,
        email=data.email,
        password=data.password,
        nombre=data.nombre,
        role_nombre="mechanic"
    )

    # 3. Le creamos el perfil de Mecánico y lo amarramos al taller de su jefe
    nuevo_perfil = Mechanic(
        user_id=nuevo_usuario.id,
        ci=data.ci,
        workshop_id=workshop_db.id,
        is_disponible=True # Nace listo para trabajar
    )
    db.add(nuevo_perfil)
    await db.commit()
    
    return {"message": f"Mecánico {data.nombre} contratado exitosamente en {workshop_db.nombre_taller}"}