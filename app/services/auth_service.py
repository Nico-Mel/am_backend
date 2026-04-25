"""
Lógica de negocio asíncrona para autenticación. Accede a BD vía SQLAlchemy.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload  
from sqlalchemy.exc import IntegrityError

from app.models.user import User, Role
from app.core.security import hash_password, verify_password
from fastapi import HTTPException, status
from uuid import UUID


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    """Buscar usuario por email."""
    # AÑADIDO: .options(joinedload(User.role))
    stmt = select(User).options(joinedload(User.role)).where(User.email == email).where(User.is_active == True)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: UUID) -> User | None:
    """Buscar usuario por ID."""
    # AÑADIDO: .options(joinedload(User.role))
    stmt = select(User).options(joinedload(User.role)).where(User.id == user_id).where(User.is_active == True)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_or_create_default_role(db: AsyncSession, role_name: str = "driver") -> Role:
    """
    Obtener rol por nombre o crear si no existe.
    """
    stmt = select(Role).where(Role.nombre == role_name)
    result = await db.execute(stmt)
    role = result.scalar_one_or_none()
    
    if role is None:
        role = Role(nombre=role_name, descripcion=f"Rol {role_name}", is_active=True)
        db.add(role)
        await db.commit()
        await db.refresh(role)
    
    return role


async def create_user(
    db: AsyncSession,
    email: str,
    password: str,
    nombre: str,
    telefono: str | None = None,
    foto_url: str | None = None,
    role_nombre: str = "driver",
) -> User:
    """
    Crear nuevo usuario. Hashea password automáticamente.
    """
    existing_user = await get_user_by_email(db, email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    role = await get_or_create_default_role(db, role_nombre)
    
    user = User(
        email=email,
        password_hash=hash_password(password),
        nombre=nombre,
        telefono=telefono,
        foto_url=foto_url,
        role_id=role.id,
        is_active=True,
    )
    
    try:
        db.add(user)
        await db.flush() # Usamos flush en vez de commit para obtener el user.id pero mantener la transacción abierta
                
        # EL TRUCO MÁGICO: Si es driver, le creamos el perfil vacío de una vez
        if role_nombre == "driver":
            from app.models.profiles import Driver
            perfil_vacio = Driver(user_id=user.id) # ci y nit quedarán en null por defecto
            db.add(perfil_vacio)
                    
        await db.commit()
                
        # SOLUCIÓN MISSING GREENLET: En lugar de usar db.refresh(user), 
        # buscamos el usuario completo incluyendo su rol para retornarlo.
        stmt = select(User).options(joinedload(User.role)).where(User.id == user.id)
        result = await db.execute(stmt)
        return result.scalar_one()
        
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User | None:
    """
    Validar credenciales. Retorna User si son válidas, None si no.
    """
    user = await get_user_by_email(db, email)
    
    if not user:
        return None
    
    if not verify_password(password, user.password_hash):
        return None
    
    return user