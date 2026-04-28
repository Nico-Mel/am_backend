from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from typing import Annotated

import pandas as pd
import io
from fastapi.responses import Response
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from fastapi import HTTPException
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import pandas as pd
import io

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

@router.get("/manager/ganancias-mecanico")
async def get_ganancias_por_mecanico(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Reporte de cuánto dinero ha generado cada mecánico"""
    
    # 1. Buscamos el taller del manager
    stmt_ws = select(Workshop).where(Workshop.user_id == current_user.id)
    taller = (await db.execute(stmt_ws)).scalar_one_or_none()
    if not taller:
        return {"error": "Sin taller"}

    # 2. Agrupamos por mecánico y sumamos el costo final
    stmt = (
        select(User.nombre, func.sum(ServiceRequest.costo_final), func.count(ServiceRequest.id))
        .join(Mechanic, ServiceRequest.mechanic_id == Mechanic.id)
        .join(User, Mechanic.user_id == User.id) # Para sacar el nombre real
        .where(Mechanic.workshop_id == taller.id)
        .where(ServiceRequest.estado == "completado")
        .group_by(User.nombre)
    )
    resultados = (await db.execute(stmt)).all()

    # 3. Formateamos la respuesta
    reporte = [
        {
            "mecanico": f"{r[0]}".strip(),
            "total_ganado": float(r[1] or 0),
            "auxilios_realizados": r[2]
        }
        for r in resultados
    ]
    return reporte


@router.get("/manager/ganancias-problema")
async def get_ganancias_por_problema(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Reporte de cuáles son los problemas/daños más rentables"""
    
    stmt_ws = select(Workshop).where(Workshop.user_id == current_user.id)
    taller = (await db.execute(stmt_ws)).scalar_one_or_none()
    if not taller:
        return {"error": "Sin taller"}

    stmt = (
        select(ServiceCategory.nombre, func.sum(ServiceRequest.costo_final), func.count(ServiceRequest.id))
        .join(ServiceRequest, ServiceRequest.category_id == ServiceCategory.id)
        .join(Mechanic, ServiceRequest.mechanic_id == Mechanic.id)
        .where(Mechanic.workshop_id == taller.id)
        .where(ServiceRequest.estado == "completado")
        .group_by(ServiceCategory.nombre)
    )
    resultados = (await db.execute(stmt)).all()

    reporte = [
        {
            "problema": r[0],
            "total_ganado": float(r[1] or 0),
            "cantidad_casos": r[2]
        }
        for r in resultados
    ]
    return reporte

# ... (tus imports y funciones anteriores) ...
@router.get("/manager/exportar-ganancias/csv")
async def exportar_ganancias_csv(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Descarga directa del reporte en CSV"""
    reporte = await get_ganancias_por_mecanico(current_user, _, db)
    if isinstance(reporte, dict) and "error" in reporte:
         raise HTTPException(status_code=400, detail="Sin taller")

    df = pd.DataFrame(reporte)
    # Renombrar columnas para que se vean bonitas
    df.rename(columns={'mecanico': 'Mecánico', 'total_ganado': 'Total Ganado (BOB)', 'auxilios_realizados': 'Auxilios Completados'}, inplace=True)
    
    # El index=False evita que imprima el número de fila
    csv_data = df.to_csv(index=False, encoding='utf-8-sig')

    # Los headers correctos para forzar la descarga en el navegador
    headers = {
        "Content-Disposition": "attachment; filename=reporte_financiero_taller.csv",
        "Content-Type": "text/csv; charset=utf-8"
    }
    return Response(content=csv_data, media_type="text/csv", headers=headers)


@router.get("/manager/exportar-ganancias/pdf")
async def exportar_ganancias_pdf(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Descarga directa del reporte en un PDF Ejecutivo"""
    reporte = await get_ganancias_por_mecanico(current_user, _, db)
    if isinstance(reporte, dict) and "error" in reporte:
         raise HTTPException(status_code=400, detail="Sin taller")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    # Título Ejecutivo
    title = Paragraph("<b>Reporte Financiero de Ganancias por Mecánico</b>", styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 20))

    # Cabeceras de la tabla
    data = [["Mecánico", "Auxilios Completados", "Total Ganado (BOB)"]]
    
    # Llenar datos y sumar total
    gran_total = 0
    for item in reporte:
        ganancia = item['total_ganado']
        gran_total += ganancia
        data.append([item['mecanico'], str(item['auxilios_realizados']), f"{ganancia:.2f}"])

    # Fila final de Total
    data.append(["TOTAL GENERAL", "", f"{gran_total:.2f}"])

    # Estilos de la tabla (Colores, bordes, alineación)
    t = Table(data, colWidths=[200, 150, 150])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#232f3e')), # Azul oscuro (Navy)
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -2), colors.HexColor('#f4f7f9')), # Gris claro alterno
        ('GRID', (0, 0), (-1, -2), 1, colors.silver),
        # Estilo fila final (Total)
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e2e8f0')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#1e293b')),
        ('LINEABOVE', (0, -1), (-1, -1), 2, colors.HexColor('#4f46e5')),
    ]))
    
    elements.append(t)
    doc.build(elements)
    
    buffer.seek(0)
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=reporte_ejecutivo_taller.pdf"}
    )

@router.get("/manager/exportar-problemas/csv")
async def exportar_problemas_csv(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Descarga directa del reporte de problemas en CSV"""
    reporte = await get_ganancias_por_problema(current_user, _, db)
    if isinstance(reporte, dict) and "error" in reporte:
         raise HTTPException(status_code=400, detail="Sin taller")

    df = pd.DataFrame(reporte)
    # Renombrar columnas para Excel
    df.rename(columns={'problema': 'Problema Frecuente', 'total_ganado': 'Total Generado (BOB)', 'cantidad_casos': 'Casos Atendidos'}, inplace=True)
    
    csv_data = df.to_csv(index=False, encoding='utf-8-sig')

    headers = {
        "Content-Disposition": "attachment; filename=reporte_problemas_taller.csv",
        "Content-Type": "text/csv; charset=utf-8"
    }
    return Response(content=csv_data, media_type="text/csv", headers=headers)


@router.get("/manager/exportar-problemas/pdf")
async def exportar_problemas_pdf(
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(require_role(["manager"]))],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Descarga directa del reporte de problemas en PDF Ejecutivo"""
    reporte = await get_ganancias_por_problema(current_user, _, db)
    if isinstance(reporte, dict) and "error" in reporte:
         raise HTTPException(status_code=400, detail="Sin taller")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    # Título
    title = Paragraph("<b>Reporte Financiero por Problemas Frecuentes</b>", styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 20))

    # Cabeceras
    data = [["Problema Frecuente", "Casos Atendidos", "Total Generado (BOB)"]]
    
    gran_total = 0
    for item in reporte:
        ganancia = item['total_ganado']
        gran_total += ganancia
        data.append([item['problema'], str(item['cantidad_casos']), f"{ganancia:.2f}"])

    data.append(["TOTAL GENERAL", "", f"{gran_total:.2f}"])

    # El mismo estilo ejecutivo azul marino y gris
    t = Table(data, colWidths=[200, 150, 150])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#232f3e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -2), colors.HexColor('#f4f7f9')),
        ('GRID', (0, 0), (-1, -2), 1, colors.silver),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e2e8f0')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#1e293b')),
        ('LINEABOVE', (0, -1), (-1, -1), 2, colors.HexColor('#4f46e5')),
    ]))
    
    elements.append(t)
    doc.build(elements)
    
    buffer.seek(0)
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=reporte_problemas_taller.pdf"}
    )