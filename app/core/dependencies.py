"""
FastAPI dependencies: inyección de sesión BD, usuario autenticado, validación de roles.
"""

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload  # <- IMPORTANTE: Añadimos esto
from typing import Annotated, Optional, List

from app.core.database import get_db
from app.core.security import oauth2_scheme, decode_token
from app.models.user import User
from app.schemas.auth import TokenData


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = decode_token(token)
    if payload is None:
        raise credentials_exception
    
    user_id: str = payload.get("user_id")
    if user_id is None:
        raise credentials_exception
    
    token_data = TokenData(
        user_id=user_id,
        email=payload.get("email", ""),
        role_nombre=payload.get("role_nombre", ""),
        permissions=payload.get("permissions", []),
    )
    
    # SOLUCIÓN AL ERROR MISSINGGREENLET: Usamos joinedload para traer el rol junto con el usuario
    stmt = select(User).options(joinedload(User.role)).where(User.id == token_data.user_id).where(User.is_active == True)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user


def require_role(required_roles: List[str]):
    async def verify_role(current_user: Annotated[User, Depends(get_current_user)]) -> None:
        # Ahora current_user.role.nombre funcionará perfecto
        if current_user.role.nombre not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Forbidden: required role in {required_roles}",
            )
    
    return verify_role