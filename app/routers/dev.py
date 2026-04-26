from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db, async_engine
from app.core.config import get_settings
# Importamos el Base para poder borrar y crear tablas
from app.models.base import Base # O de donde importes tu Base normalmente
# Importamos tu función del seeder
from seed_first import run_seeder

router = APIRouter()
settings = get_settings()

# Un pequeño seguro de vida: Si no estamos en desarrollo, esto explota
def require_dev_env():
    if settings.APP_ENV != "development":
        raise HTTPException(
            status_code=403, 
            detail="¡PELIGRO! Esta acción solo está permitida en entorno de desarrollo."
        )

@router.post("/reset-db", dependencies=[Depends(require_dev_env)])
async def reset_database():
    """
    ⚠️ BOMBA NUCLEAR: Borra absolutamente todas las tablas y las vuelve a crear en blanco.
    """
    try:
        async with async_engine.begin() as conn:
            # Primero destruimos todo
            print("💥 Destruyendo base de datos...")
            await conn.run_sync(Base.metadata.drop_all)
            
            # Luego construimos todo nuevecito
            print("🏗️ Reconstruyendo tablas...")
            await conn.run_sync(Base.metadata.create_all)
            
        return {"mensaje": "Base de datos reseteada y limpia como una patena. 💥✨"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al resetear: {str(e)}")

@router.post("/seed-db", dependencies=[Depends(require_dev_env)])
async def seed_database():
    """
    🌱 PLANTA LA SEMILLA: Corre tu archivo seed_first.py para poblar los datos.
    """
    try:
        print("🌱 Iniciando siembra desde la API...")
        # Llamamos a tu función asíncrona directamente
        await run_seeder()
        return {"mensaje": "¡Datos sembrados exitosamente! 🌱🚜"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al sembrar: {str(e)}")