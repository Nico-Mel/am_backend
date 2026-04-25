"""
FastAPI entry point. Instancia la aplicación, configura middleware y routers.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import get_settings
from app.routers import auth
from app.routers import profiles
from app.routers import vehicles
from app.routers import service_request
from app.routers import services
from app.routers import offers
from app.routers import satellites
from app.routers import admin
from app.routers import workshop

from app.models.user import Role
from app.core.database import async_sessionmaker
from app.core.database import get_db
from sqlalchemy import select
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eventos de startup y shutdown."""
    print(f"✓ {settings.APP_NAME} v{settings.APP_VERSION} started")
    print(f"✓ Environment: {settings.APP_ENV}")
    print(f"✓ Database: {settings.database_url_async}")
    
    # --- LA MAGIA DEL SEEDER (Versión a prueba de balas) ---
    async for db in get_db():
        roles_necesarios = ["admin", "manager", "mechanic", "driver"]
        for nombre in roles_necesarios:
            result = await db.execute(select(Role).where(Role.nombre == nombre))
            if not result.scalar_one_or_none():
                db.add(Role(nombre=nombre, descripcion=f"Rol de {nombre}"))
        await db.commit()
        print("✓ Roles verificados y sembrados en la BD.")
        break # Salimos del loop apenas termine
    # -------------------------------------------------------
    
    yield
    print("✓ Server shutdown")


# Crear instancia FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    description="API REST para plataforma de asistencia vehicular",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir routers
app.include_router(auth.router)
app.include_router(profiles.router)  
app.include_router(vehicles.router)
app.include_router(service_request.router)
app.include_router(services.router)
app.include_router(offers.router)
app.include_router(satellites.router)
app.include_router(admin.router)
app.include_router(workshop.router)
# Endpoint raíz
@app.get("/")
async def root():
    """Health check."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
    }
