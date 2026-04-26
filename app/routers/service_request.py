"""
Endpoints para la gestión de Solicitudes de Auxilio (Service Requests).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Annotated, List
from uuid import UUID
from sqlalchemy.orm import joinedload, selectinload
from datetime import datetime, timezone

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.profiles import Driver
from app.models.services import Specialty, ServiceCategory
from app.schemas.service_request import ServiceRequestCreate, ServiceRequestResponse, ServiceRequestUpdate
from app.models.service_request import ServiceRequest
from app.models.services import ServiceCategory
from app.models.profiles import Mechanic, Workshop
from app.models.vehicle import Vehicle
from app.services import service_request as request_service
from app.services.profile_service import get_driver_by_user

from app.services.ai_service import analizar_danio_vehiculo

router = APIRouter(prefix="/service-requests", tags=["Solicitudes de Auxilio"])

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_service_request(
    data: ServiceRequestCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """El Conductor pide auxilio y la IA determina qué categoría/especialidad necesita."""
    
    # 1. Perfil del conductor y auto
    stmt_driver = select(Driver).where(Driver.user_id == current_user.id)
    driver_db = (await db.execute(stmt_driver)).scalar_one_or_none()
    if not driver_db:
        raise HTTPException(status_code=400, detail="Debes completar tu perfil de conductor primero.")

    stmt_vehiculo = select(Vehicle).where(Vehicle.driver_id == driver_db.id)
    vehiculo_db = (await db.execute(stmt_vehiculo)).scalars().first()
    if not vehiculo_db:
        raise HTTPException(status_code=400, detail="Debes registrar un auto antes de pedir auxilio.")

    # 2. IA analiza (ahora devuelve Categoría)
    print("Consultando a la IA sobre el daño...")
    ia_resultado = analizar_danio_vehiculo(data.foto_url)
    nombre_categoria = ia_resultado.get("categoria_recomendada", "Falla de Motor")
    
    # 3. Buscamos la Categoría en DB y unimos su Especialidad
    stmt_cat = select(ServiceCategory).options(joinedload(ServiceCategory.specialty)).where(ServiceCategory.nombre == nombre_categoria)
    categoria_db = (await db.execute(stmt_cat)).scalar_one_or_none()
    
    if not categoria_db:
        raise HTTPException(status_code=500, detail=f"La IA sugirió {nombre_categoria}, pero no existe.")

    # Sacamos el nombre de la especialidad para guardarlo en texto
    nombre_especialidad = categoria_db.specialty.nombre if categoria_db.specialty else "General"

    # 4. Guardamos el pedido (¡Ahora sí con precios y categoría!)
    nuevo_pedido = ServiceRequest(
        driver_id=driver_db.id,
        vehicle_id=vehiculo_db.id,
        category_id=categoria_db.id, # <- ID Real de la Categoría
        latitud=data.latitud,
        longitud=data.longitud,
        descripcion_text=data.descripcion_text,
        foto_url=data.foto_url,
        ia_tipo_danio=nombre_especialidad, # <- Guardamos el nombre de la especialidad
        ia_confianza=ia_resultado.get("ia_confianza", 50),
        costo_estimado=categoria_db.costo_estm_min # <- Precio mínimo de esa categoría
    )
    
    db.add(nuevo_pedido)
    await db.commit()
    await db.refresh(nuevo_pedido)
    
    return nuevo_pedido

@router.get("/me", response_model=List[ServiceRequestResponse])
async def get_my_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["driver"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Obtiene el historial de auxilios pedidos por el conductor autenticado.
    """
    driver_profile = await get_driver_by_user(db, current_user.id)
    if not driver_profile:
        return [] # Si no tiene perfil, devolvemos lista vacía
        
    return await request_service.get_requests_by_driver(db, driver_profile.id)

@router.get("/pending")
async def get_pending_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["mechanic", "manager", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Obtiene pendientes Y TRAE EL NOMBRE DEL CLIENTE Y VEHÍCULO."""
    stmt = (
        select(ServiceRequest)
        .where(ServiceRequest.estado == "pendiente")
        .options(
            joinedload(ServiceRequest.driver).joinedload(Driver.user), # < Trae el nombre!
            joinedload(ServiceRequest.vehicle)                         # < Trae la placa!
        )
    )
    result = await db.execute(stmt)
    pendientes = result.scalars().all()

    # Devolvemos la lista aplanada para que el Front la entienda
    respuesta = []
    for req in pendientes:
        respuesta.append({
            "id": req.id,
            "estado": req.estado,
            "ia_tipo_danio": req.ia_tipo_danio,
            "ia_confianza": req.ia_confianza,
            "descripcion_text": req.descripcion_text,
            "driver_id": str(req.driver_id),
            # ¡AQUÍ MANDAMOS EL NOMBRE PARA EL FRONT!
            "driver_nombre": req.driver.user.nombre if (req.driver and req.driver.user) else "Cliente Anónimo",
            "vehiculo_placa": req.vehicle.placa if req.vehicle else "Sin auto"
        })
    return respuesta

@router.get("/assigned") # <-- Le quitamos el response_model para evitar errores de Pydantic
async def get_assigned_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Ruta para el Mecánico: Trae sus trabajos con datos de cliente y auto aplanados."""
    # 1. Obtener perfil de mecánico
    stmt_mech = select(Mechanic).where(Mechanic.user_id == current_user.id)
    mechanic_db = (await db.execute(stmt_mech)).scalar_one_or_none()
    
    if not mechanic_db:
        raise HTTPException(status_code=404, detail="Perfil de mecánico no encontrado.")

    # 2. Buscar solicitudes con JOINs cargados
    stmt = (
        select(ServiceRequest)
        .where(ServiceRequest.mechanic_id == mechanic_db.id)
        .options(
            joinedload(ServiceRequest.driver).joinedload(Driver.user),
            joinedload(ServiceRequest.vehicle)
        )
    )
    result = await db.execute(stmt)
    solicitudes = result.scalars().all()

    # 3. Formatear la respuesta EXACTAMENTE como la necesita el Front
    respuesta = []
    for req in solicitudes:
        respuesta.append({
            "id": str(req.id),
            "estado": req.estado,
            "ia_tipo_danio": req.ia_tipo_danio or "General",
            "descripcion_text": req.descripcion_text,
            "driver_nombre": req.driver.user.nombre if (req.driver and req.driver.user) else "Cliente Anónimo",
            "vehiculo_placa": req.vehicle.placa if req.vehicle else "Sin placa",
            "created_at": req.created_at.isoformat() if req.created_at else None
        })
    return respuesta

@router.get("/workshop-history", response_model=list) 
async def get_workshop_history(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager", "admin"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Obtiene el historial completo de auxilios del taller con nombre del cliente.
    """
    # 1. Buscamos el taller del manager actual
    stmt_workshop = select(Workshop).where(Workshop.user_id == current_user.id)
    workshop = (await db.execute(stmt_workshop)).scalar_one_or_none()
    
    if not workshop:
        raise HTTPException(status_code=404, detail="No tienes un taller registrado.")

    # 2. Buscamos las solicitudes haciendo un JOIN con los mecánicos del taller
    stmt_requests = (
        select(ServiceRequest)
        .join(Mechanic, ServiceRequest.mechanic_id == Mechanic.id)
        .where(Mechanic.workshop_id == workshop.id)
        .options(
            joinedload(ServiceRequest.category),
            joinedload(ServiceRequest.mechanic).joinedload(Mechanic.user),
            joinedload(ServiceRequest.vehicle),
            # ¡AQUÍ ESTÁ LA MAGIA! Traemos el perfil del conductor y su usuario
            joinedload(ServiceRequest.driver).joinedload(Driver.user) 
        )
    )
    
    result = await db.execute(stmt_requests)
    solicitudes_db = result.scalars().all()
    
    # 3. Aplanamos los datos para Angular
    respuesta = []
    for req in solicitudes_db:
        respuesta.append({
            "id": req.id,
            "estado": req.estado,
            "descripcion_text": req.descripcion_text,
            "ia_tipo_danio": req.ia_tipo_danio,
            "costo_estimado": req.costo_estimado,
            "costo_final": req.costo_final,
            "categoria_nombre": req.category.nombre if req.category else "Sin categoría",
            "mecanico_nombre": req.mechanic.user.nombre if (req.mechanic and req.mechanic.user) else "Sin asignar",
            "vehiculo_placa": req.vehicle.placa if req.vehicle else "Sin placa",
            # ¡NUEVO CAMPO PARA EL FRONTEND!
            "driver_nombre": req.driver.user.nombre if (req.driver and req.driver.user) else "Cliente Anónimo"
        })
        
    return respuesta

@router.patch("/{request_id}")
async def update_request(
    request_id: UUID,
    data: ServiceRequestUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Actualiza la solicitud (El mecánico cambia a por_pagar y fija el costo_final)"""
    stmt = select(ServiceRequest).where(ServiceRequest.id == request_id)
    req = (await db.execute(stmt)).scalar_one_or_none()
    
    if not req:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")

    # Esto actualiza dinámicamente el "costo_final" si el frontend lo manda
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(req, key, value)

    # El hack de las fechas seguro
    if "estado" in update_data:
        ahora = datetime.now(timezone.utc).replace(tzinfo=None)
        
        if update_data["estado"] == "asignado":
            req.acc_date = ahora
        elif update_data["estado"] == "por_pagar":
            # Guardamos la fecha en la que el mecánico terminó el trabajo físico
            req.comp_date = ahora 

    await db.commit()
    
    return {
        "id": req.id,
        "estado": req.estado,
        "mechanic_id": req.mechanic_id,
        "costo_final": req.costo_final
    }

@router.get("/{request_id}/matches", response_model=list)
async def get_matching_mechanics_for_request(
    request_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    # 1. Obtenemos la solicitud CON su categoría para saber la especialidad
    # Asegúrate de importar Specialty en tu archivo de rutas si no lo tienes
    from app.models.services import Specialty 
    
    stmt_req = select(ServiceRequest).options(joinedload(ServiceRequest.category)).where(ServiceRequest.id == request_id)
    request_db = (await db.execute(stmt_req)).scalar_one_or_none()

    if not request_db or not request_db.category_id:
        raise HTTPException(status_code=400, detail="La solicitud no existe o no tiene categoría.")

    # 2. Buscamos mecánicos filtrando por la especialidad exacta
    stmt = (
        select(Mechanic)
        .join(Mechanic.specialties)
        .options(joinedload(Mechanic.user))
        .where(Mechanic.is_disponible == True)
        .where(Specialty.id == request_db.category.specialty_id) # <--- EL FILTRO MÁGICO
    )
    result = await db.execute(stmt)
    
    mecanicos_unicos = {m.id: m for m in result.scalars().all()}
    
    return [
        {
            "id": m.id, 
            "ci": m.ci, 
            "rating": m.avg_rating,
            "nombre": m.user.nombre if m.user else f"Mecánico {m.ci}"
        } 
        for m in mecanicos_unicos.values()
    ]