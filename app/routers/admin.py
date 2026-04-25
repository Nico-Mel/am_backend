"""
Endpoints de Administración General y Catálogos Base.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload
from typing import Annotated, List

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User, Role
from app.schemas.auth import UserResponse, RoleResponse 

# Nota: Si RoleResponse no está en auth.py, impórtalo de donde lo tengas definido.

router = APIRouter(prefix="/admin", tags=["Panel de Administración Base"])

# --- GESTIÓN DE ROLES ---

@router.get("/roles", response_model=List[RoleResponse])
async def get_all_roles(db: Annotated[AsyncSession, Depends(get_db)]):
    """Consulta rápida para ver todos los roles que existen en la BD."""
    result = await db.execute(select(Role))
    return result.scalars().all()

# --- GESTIÓN DE USUARIOS ---

@router.get("/users", response_model=List[UserResponse])
async def get_all_users(
    # Descomenta las siguientes dos líneas cuando ya tengas a tu usuario 'admin' creado, 
    # por ahora las dejo comentadas para que puedas probar el endpoint sin que te bloquee.
    # current_user: Annotated[User, Depends(get_current_user)],
    # _: Annotated[None, Depends(require_role(["admin", "manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Lista todos los usuarios del sistema junto con su rol.
    """
    # Usamos joinedload para traer el rol anidado y que Pydantic no se queje
    stmt = select(User).options(joinedload(User.role)).order_by(User.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()