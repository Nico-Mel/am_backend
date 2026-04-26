from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from typing import Annotated

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.profiles import Workshop, Mechanic
from app.models.service_request import ServiceRequest
from app.models.services import ServiceCategory

router = APIRouter(prefix="/reports", tags=["Reportes y KPIs"])

@router.get("/manager/kpis")
async def get_manager_kpis(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Devuelve los datos duros para el Dashboard del Jefe de Taller"""
    
    # 1. Buscamos el taller
    stmt_ws = select(Workshop).where(Workshop.user_id == current_user.id)
    taller = (await db.execute(stmt_ws)).scalar_one_or_none()
    if not taller:
        return {"error": "Sin taller"}

    # 2. INGRESO MENSUAL (Suma de costo_final de auxilios completados)
    stmt_ingresos = (
        select(func.sum(ServiceRequest.costo_final))
        .join(Mechanic, ServiceRequest.mechanic_id == Mechanic.id)
        .where(Mechanic.workshop_id == taller.id)
        .where(ServiceRequest.estado == "completado")
    )
    ingresos = (await db.execute(stmt_ingresos)).scalar() or 0.0

    # 3. AUXILIOS COMPLETADOS
    stmt_completados = (
        select(func.count(ServiceRequest.id))
        .join(Mechanic, ServiceRequest.mechanic_id == Mechanic.id)
        .where(Mechanic.workshop_id == taller.id)
        .where(ServiceRequest.estado == "completado")
    )
    completados = (await db.execute(stmt_completados)).scalar() or 0

    # 4. MECÁNICOS ACTIVOS
    stmt_activos = select(func.count(Mechanic.id)).where(Mechanic.workshop_id == taller.id, Mechanic.is_disponible == True)
    activos = (await db.execute(stmt_activos)).scalar() or 0

    # 5. DISTRIBUCIÓN DE DAÑOS (Para un gráfico de torta)
    stmt_danios = (
        select(ServiceCategory.nombre, func.count(ServiceRequest.id))
        .join(ServiceRequest, ServiceRequest.category_id == ServiceCategory.id)
        .join(Mechanic, ServiceRequest.mechanic_id == Mechanic.id)
        .where(Mechanic.workshop_id == taller.id)
        .group_by(ServiceCategory.nombre)
    )
    danios_raw = (await db.execute(stmt_danios)).all()
    distribucion_danios = [{"categoria": d[0], "cantidad": d[1]} for d in danios_raw]

    return {
        "ingresos_totales": float(ingresos),
        "auxilios_completados": completados,
        "mecanicos_activos": activos,
        "distribucion_danios": distribucion_danios
    }