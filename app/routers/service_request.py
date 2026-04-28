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
from fastapi import APIRouter, Depends, HTTPException, status, Form, UploadFile, File
from typing import Annotated, Optional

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
from app.utils.S3 import upload_file_to_s3

from app.services.ai_service import analizar_danio_vehiculo

router = APIRouter(prefix="/service-requests", tags=["Solicitudes de Auxilio"])
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_service_request(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    latitud: float = Form(...),
    longitud: float = Form(...),
    descripcion_text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None)
):
    # 1. Validaciones
    if not descripcion_text and not file:
        raise HTTPException(status_code=400, detail="Manda una foto o describe el problema.")

    stmt_driver = select(Driver).where(Driver.user_id == current_user.id)
    driver_db = (await db.execute(stmt_driver)).scalar_one_or_none()
    if not driver_db:
        raise HTTPException(status_code=400, detail="Perfil incompleto.")

    stmt_vehiculo = select(Vehicle).where(Vehicle.driver_id == driver_db.id)
    vehiculo_db = (await db.execute(stmt_vehiculo)).scalars().first()
    if not vehiculo_db:
        raise HTTPException(status_code=400, detail="Auto no registrado.")

    # 2. Asignar datos para la IA
# 2. Asignar datos para la IA
    texto_para_ia = None
    foto_url_final = None

    if file:
        # ¡AQUÍ ESTABA EL ERROR! 
        # Llamamos a tu función real para subir el archivo a S3
        from app.core.config import get_settings
        settings = get_settings()
        
        url_aws = upload_file_to_s3(file, settings.AWS_S3_BUCKET_NAME)
        if not url_aws:
            raise HTTPException(status_code=500, detail="Falló la subida a AWS")
            
        foto_url_final = url_aws
        texto_para_ia = foto_url_final
        
    elif descripcion_text:
        texto_para_ia = descripcion_text

    # 3. Llamar a la IA
    ia_resultado = analizar_danio_vehiculo(texto_para_ia)
    nombre_categoria = ia_resultado.get("categoria_recomendada", "Falla de Motor")
    
    stmt_cat = select(ServiceCategory).options(joinedload(ServiceCategory.specialty)).where(ServiceCategory.nombre == nombre_categoria)
    categoria_db = (await db.execute(stmt_cat)).scalar_one_or_none()

    # 4. Guardar en BD
    nuevo_pedido = ServiceRequest(
        driver_id=driver_db.id,
        vehicle_id=vehiculo_db.id,
        category_id=categoria_db.id if categoria_db else 1,
        latitud=latitud,
        longitud=longitud,
        descripcion_text=descripcion_text,
        foto_url=foto_url_final,
        ia_tipo_danio=categoria_db.specialty.nombre if (categoria_db and categoria_db.specialty) else "General",
        ia_confianza=ia_resultado.get("ia_confianza", 80),
        costo_estimado=categoria_db.costo_estm_min if categoria_db else 50,
        estado="pendiente"
    )
    
    db.add(nuevo_pedido)
    await db.commit()
    await db.refresh(nuevo_pedido)
    
    return {"message": "Éxito", "diagnostico": nuevo_pedido.ia_tipo_danio, "id": str(nuevo_pedido.id)}

@router.get("/me")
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
        
    # 1. Hacemos la consulta PRIMERO
    stmt = (
        select(ServiceRequest)
        .where(ServiceRequest.driver_id == driver_profile.id)
        .options(joinedload(ServiceRequest.mechanic).joinedload(Mechanic.user))
        .options(joinedload(ServiceRequest.vehicle))
        .order_by(ServiceRequest.created_at.desc())
    )
    result = await db.execute(stmt)
    
    # 2. AHORA SÍ podemos usar result
    solicitudes = result.scalars().all()

    # 3. Formateamos la respuesta
    respuesta = []
    for req in solicitudes:
        respuesta.append({
            "id": str(req.id),
            "estado": req.estado,
            "descripcion_text": req.descripcion_text,
            "ia_tipo_danio": req.ia_tipo_danio,
            "costo_estimado": req.costo_estimado,
            "costo_final": req.costo_final,
            "mechanic_nombre": req.mechanic.user.nombre if (req.mechanic and req.mechanic.user) else "Sin asignar",
            "vehiculo_placa": req.vehicle.placa if req.vehicle else "Sin placa",
            "created_at": req.created_at.isoformat() if req.created_at else None
        })    
    return respuesta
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
            joinedload(ServiceRequest.category), # <--- IMPORTANTE: Cargamos la categoría
            joinedload(ServiceRequest.driver).joinedload(Driver.user),
            joinedload(ServiceRequest.vehicle)
        )
    )
    result = await db.execute(stmt)
    pendientes = result.scalars().all()

    respuesta = []
    for req in pendientes:
        respuesta.append({
            "id": str(req.id),
            "estado": req.estado,
            "ia_tipo_danio": req.ia_tipo_danio,
            "ia_confianza": req.ia_confianza,
            "categoria_nombre": req.category.nombre if req.category else "General", # <--- Agregamos esto"
            "costo_estimado": req.costo_estimado, # <--- Agregamos esto
            "descripcion_text": req.descripcion_text,
            "driver_id": str(req.driver_id),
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
            "costo_estimado": req.costo_estimado, # ¡AQUÍ ESTÁ!
            "costo_final": req.costo_final,       # ¡Y AQUÍ!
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
    # 1. Obtenemos la solicitud para saber la especialidad que necesitamos
    from app.models.services import Specialty 
    
    stmt_req = select(ServiceRequest).options(joinedload(ServiceRequest.category)).where(ServiceRequest.id == request_id)
    request_db = (await db.execute(stmt_req)).scalar_one_or_none()

    if not request_db or not request_db.category_id:
        raise HTTPException(status_code=400, detail="La solicitud no existe o no tiene categoría.")

    # 2. ¡NUEVO! Obtenemos el taller del manager que está haciendo la petición
    stmt_taller = select(Workshop).where(Workshop.user_id == current_user.id)
    taller_manager = (await db.execute(stmt_taller)).scalar_one_or_none()
    
    if not taller_manager:
        raise HTTPException(status_code=403, detail="Debes ser manager de un taller para buscar mecánicos.")

    # 3. Buscamos mecánicos filtrando por especialidad Y por el taller
    stmt = (
        select(Mechanic)
        .join(Mechanic.specialties)
        .options(joinedload(Mechanic.user))
        .where(Mechanic.is_disponible == True)
        .where(Mechanic.workshop_id == taller_manager.id) # <--- EL FILTRO MÁGICO DEL TALLER
        .where(Specialty.id == request_db.category.specialty_id) # <--- EL FILTRO MÁGICO DE ESPECIALIDAD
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