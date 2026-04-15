"""
Configuración asíncrona de SQLAlchemy con asyncpg driver para PostgreSQL.

Este módulo proporciona:
- AsyncEngine: Motor asíncrono de SQLAlchemy
- AsyncSessionLocal: Session factory para crear sesiones asíncronas
- Base: Clase declarativa donde heredan todos los modelos
- get_db(): Dependency de FastAPI que inyecta la sesión en los endpoints
- init_db(): Inicializar tablas (útil para tests)

¿Por qué async?
- FastAPI es asíncrono por defecto
- SQLAlchemy 2.x soporta async con async/await nativo
- asyncpg es el driver async más rápido para PostgreSQL
- Mejor performance: sin bloqueos, manejo concurrente de múltiples requests
"""

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
    AsyncEngine,
)
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.pool import NullPool, QueuePool

from app.core.config import get_settings

# Instancia global de la clase base para todos los modelos
# Todos los modelos heredan de Base para que SQLAlchemy sepa que son mapeables
Base = declarative_base()


def get_async_engine() -> AsyncEngine:
    """
    Crea el AsyncEngine de SQLAlchemy configurado para asyncpg.
    
    ¿Qué hace esto?
    - create_async_engine() crea un engine asíncrono (no usa threading)
    - echo=True loguea todas las queries SQL (solo en desarrollo, muy verbose)
    - pool_size: número de conexiones en el pool de conexiones
    - max_overflow: conexiones extra cuando el pool está lleno
    - pool_recycle: recicla conexiones cada N segundos (evita "timeout" de DB)
    - pool_pre_ping: antes de usar una conexión del pool, valida que esté viva
    
    En producción (AWS RDS), los timeouts de red son comunes, así que
    pool_recycle y pool_pre_ping son críticos.
    """
    settings = get_settings()
    
    # En producción, usar QueuePool (mejor para conexiones de larga vida)
    # En tests, usar NullPool (crea conexión nueva cada vez, evita conflictos)
    pool_class = NullPool if settings.is_development else QueuePool
    
    engine = create_async_engine(
        settings.database_url_async,
        echo=settings.DATABASE_ECHO,  # Loguear SQL queries
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=True,  # Validar conexión antes de usar
        poolclass=pool_class if not settings.is_development else None,
    )
    
    return engine


# Crear el engine global (singleton)
async_engine = get_async_engine()


# AsyncSessionLocal es la factory para crear sesiones asíncronas
# Es como sessionmaker() en SQLAlchemy sync, pero para async
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Los objetos quedan válidos después de commit
)


async def get_db() -> AsyncSession:
    """
    Dependency de FastAPI que inyecta una sesión asíncrona en los endpoints.
    
    Uso en routers:
        from fastapi import Depends
        from app.core.database import get_db
        from sqlalchemy.ext.asyncio import AsyncSession
        
        @router.get("/users")
        async def list_users(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(User))
            users = result.scalars().all()
            return users
    
    ¿Cómo funciona?
    1. FastAPI llama a get_db() cuando se ejecuta el endpoint
    2. Se crea una nueva sesión (AsyncSessionLocal())
    3. Se inyecta en el endpoint vía el parámetro `db`
    4. Después de que termina el endpoint, `yield` retorna control
    5. El bloque `finally` cierra la sesión (cleanup)
    
    Este patrón con `yield` es fundamental en FastAPI dependencies
    para cleanup: se ejecuta el código antes de `yield` (setup)
    y después de `yield` (teardown/cleanup).
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """
    Crea todas las tablas en la base de datos.
    
    ¿Cuándo usar?
    - Pruebas: crear tablas al iniciar tests
    - Desarrollo: setup inicial (aunque preferimos Alembic)
    - NO en producción: usa Alembic para migraciones versionadas
    
    Uso:
        from app.core.database import init_db
        
        # En tests (conftest.py)
        @pytest.fixture(scope="function")
        async def db():
            await init_db()
            yield
            await drop_all_tables()
    """
    async with async_engine.begin() as conn:
        # DDL (CREATE TABLE) debe ejecutarse dentro de una transacción explícita
        # conn.run_sync() permite ejecutar código sync dentro de async context
        await conn.run_sync(Base.metadata.create_all)


async def drop_db() -> None:
    """
    Elimina todas las tablas. Útil solo para tests.
    
    NUNCA ejecutar en producción.
    """
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
