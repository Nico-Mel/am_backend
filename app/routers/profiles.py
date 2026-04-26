"""
Endpoints para la creación y consulta de perfiles.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.profiles import DriverCreate, DriverResponse, MechanicCreate, MechanicResponse, WorkshopCreate, WorkshopResponse
from app.schemas.profiles import DriverUpdate, MechanicUpdate, WorkshopUpdate
from app.services import profile_service
from app.services.auth_service import create_user
from app.models.profiles import Workshop, Mechanic, Driver

router = APIRouter(prefix="/profiles", tags=["Perfiles"])

@router.post("/driver", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
async def create_driver_profile(
    data: DriverCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Crea el perfil de conductor para el usuario autenticado."""
    return await profile_service.create_driver(db, current_user.id, data)

@router.post("/mechanic", response_model=MechanicResponse, status_code=status.HTTP_201_CREATED)
async def create_mechanic_profile(
    data: MechanicCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Crea el perfil de mecánico para el usuario autenticado."""
    return await profile_service.create_mechanic(db, current_user.id, data)

@router.post("/workshop", response_model=WorkshopResponse, status_code=status.HTTP_201_CREATED)
async def register_workshop_and_manager(
    data: WorkshopCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Ruta pública: Registra un nuevo Taller y crea automáticamente 
    la cuenta de usuario (Manager) asociada.
    """
    # 1. Creamos al usuario con el rol de manager
    nuevo_usuario = await create_user(
        db=db,
        email=data.email,
        password=data.password,
        nombre=data.nombre_manager,
        role_nombre="manager"
    )

    # 2. Le creamos el perfil del Taller usando su nuevo ID
    nuevo_taller = Workshop(
        user_id=nuevo_usuario.id,
        nombre_taller=data.nombre_taller,
        direccion=data.direccion,
        latitud=data.latitud,
        longitud=data.longitud,
        hora_apertura=data.hora_apertura,
        hora_cierre=data.hora_cierre,
        qr_pago_url=data.qr_pago_url
    )
    
    db.add(nuevo_taller)
    await db.commit()
    await db.refresh(nuevo_taller)
    
    return nuevo_taller

@router.get("/driver/me", response_model=DriverResponse)
async def get_driver_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Obtiene los datos del conductor autenticado."""
    stmt = select(Driver).where(Driver.user_id == current_user.id)
    perfil = (await db.execute(stmt)).scalar_one_or_none()
    
    if not perfil:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")
    
    return perfil

@router.patch("/driver/me", response_model=DriverResponse)
async def update_driver_profile(
    data: DriverUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Actualiza los datos del conductor y de su cuenta de usuario."""
    # 1. Actualizar User
    update_data = data.model_dump(exclude_unset=True)
    if "nombre" in update_data: current_user.nombre = update_data["nombre"]
    if "telefono" in update_data: current_user.telefono = update_data["telefono"]
    if "foto_url" in update_data: current_user.foto_url = update_data["foto_url"]

    # 2. Actualizar Driver
    stmt = select(Driver).where(Driver.user_id == current_user.id)
    perfil = (await db.execute(stmt)).scalar_one_or_none()
    
    if not perfil:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")

    if "ci" in update_data: perfil.ci = update_data["ci"]
    if "nit" in update_data: perfil.nit = update_data["nit"]

    await db.commit()
    await db.refresh(perfil)
    return perfil

@router.get("/mechanic/me")
async def get_mechanic_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Obtiene los datos del mecánico autenticado con sus especialidades y datos de usuario."""
    stmt = (
        select(Mechanic)
        .where(Mechanic.user_id == current_user.id)
        .options(
            joinedload(Mechanic.user),          # <-- Traemos teléfono, nombre, etc.
            selectinload(Mechanic.specialties)  # <-- Traemos especialidades
        )
    )
    perfil = (await db.execute(stmt)).scalar_one_or_none()
    
    if not perfil:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")
    
    # Aplanamos los datos para que el Frontend no sufra
    return {
        "id": perfil.id,
        "ci": perfil.ci,
        "is_disponible": perfil.is_disponible,
        "avg_rating": perfil.avg_rating,
        "nombre": perfil.user.nombre if perfil.user else "",
        "telefono": perfil.user.telefono if perfil.user else "",
        "email": perfil.user.email if perfil.user else "",
        "foto_url": perfil.user.foto_url if perfil.user else "",
        "specialties": [esp.nombre for esp in perfil.specialties]
    }

@router.patch("/mechanic/me")
async def update_mechanic_profile(
    data: MechanicUpdate, # Asegúrate de tener este schema
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Actualiza los datos del mecánico y de su cuenta de usuario."""
    update_data = data.model_dump(exclude_unset=True)
    
    # 1. Actualizamos el User (Teléfono, nombre, foto)
    if "nombre" in update_data: current_user.nombre = update_data["nombre"]
    if "telefono" in update_data: current_user.telefono = update_data["telefono"]
    if "foto_url" in update_data: current_user.foto_url = update_data["foto_url"]

    # 2. Obtenemos el perfil para actualizarlo y devolverlo completo
    stmt = select(Mechanic).where(Mechanic.user_id == current_user.id).options(
        joinedload(Mechanic.user),
        selectinload(Mechanic.specialties)
    )
    perfil = (await db.execute(stmt)).scalar_one_or_none()
    
    if not perfil:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")

    if "ci" in update_data: perfil.ci = update_data["ci"]
    if "is_disponible" in update_data: perfil.is_disponible = update_data["is_disponible"]

    await db.commit()
    await db.refresh(perfil)
    
    # Devolvemos el mismo formato plano
    return {
        "id": perfil.id,
        "ci": perfil.ci,
        "is_disponible": perfil.is_disponible,
        "nombre": perfil.user.nombre,
        "telefono": perfil.user.telefono,
        "specialties": [esp.nombre for esp in perfil.specialties]
    }

@router.get("/workshop/me")
async def get_workshop_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Obtiene los datos del taller autenticado, incluyendo info del dueño."""
    stmt = (
        select(Workshop)
        .where(Workshop.user_id == current_user.id)
        .options(joinedload(Workshop.user)) # <-- Clave para sacar teléfono del manager
    )
    perfil = (await db.execute(stmt)).scalar_one_or_none()
    
    if not perfil:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")
    
    return {
        "id": perfil.id,
        "nombre_taller": perfil.nombre_taller,
        "direccion": perfil.direccion,
        "hora_apertura": perfil.hora_apertura,
        "hora_cierre": perfil.hora_cierre,
        "qr_pago_url": perfil.qr_pago_url,
        # Info del dueño sacada de la tabla User:
        "dueño_nombre": perfil.user.nombre if perfil.user else "",
        "telefono_contacto": perfil.user.telefono if perfil.user else "" 
    }

@router.patch("/workshop/me")
async def update_workshop_profile(
    data: WorkshopUpdate, # Asegúrate de que este schema tenga los campos correctos
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Actualiza SOLO los datos del taller (ignora la cuenta de usuario)."""
    update_data = data.model_dump(exclude_unset=True)

    stmt = select(Workshop).where(Workshop.user_id == current_user.id).options(joinedload(Workshop.user))
    perfil = (await db.execute(stmt)).scalar_one_or_none()
    
    if not perfil:
        raise HTTPException(status_code=404, detail="Perfil no encontrado.")

    # Actualizar EXCLUSIVAMENTE campos del taller
    for campo in ["nombre_taller", "direccion", "latitud", "longitud", "hora_apertura", "hora_cierre", "qr_pago_url"]:
        if campo in update_data:
            setattr(perfil, campo, update_data[campo])

    await db.commit()
    await db.refresh(perfil)
    
    # Devolvemos la info actualizada
    return {
        "id": perfil.id,
        "nombre_taller": perfil.nombre_taller,
        "direccion": perfil.direccion,
        "hora_apertura": perfil.hora_apertura,
        "hora_cierre": perfil.hora_cierre,
        "qr_pago_url": perfil.qr_pago_url,
        "telefono_contacto": perfil.user.telefono if perfil.user else ""
    }