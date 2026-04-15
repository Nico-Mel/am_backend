"""
FastAPI entry point. Instancia la aplicación, configura middleware y routers.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import get_settings
from app.routers import auth

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eventos de startup y shutdown."""
    print(f"✓ {settings.APP_NAME} v{settings.APP_VERSION} started")
    print(f"✓ Environment: {settings.APP_ENV}")
    print(f"✓ Database: {settings.database_url_async}")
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
