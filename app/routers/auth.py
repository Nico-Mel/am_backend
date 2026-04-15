"""
Router de autenticación: /auth/register, /auth/login, /auth/me
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import UserCreate, UserResponse, Token
from app.services.auth_service import create_user, authenticate_user
from datetime import timedelta

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """
    Registrar nuevo usuario.
    """
    user = await create_user(
        db=db,
        email=user_data.email,
        password=user_data.password,
        nombre=user_data.nombre,
        telefono=user_data.telefono,
        foto_url=user_data.foto_url,  # <--- AÑADIDO: Pasamos la foto al servicio
        role_nombre=user_data.role_nombre,
    )
    return user


@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Token:
    """
    Login con email y password. Retorna JWT.
    """
    user = await authenticate_user(db, form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Crear JWT
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={
            "user_id": str(user.id),
            "email": user.email,
            "role_nombre": user.role.nombre,
            # <--- ELIMINADO: Ya no intentamos sacar permisos que no existen
        },
        expires_delta=access_token_expires,
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    Obtener usuario autenticado actual.
    """
    return current_user