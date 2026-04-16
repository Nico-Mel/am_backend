from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from alembic import context

# Importar modelos
from app.models.base import Base
from app.models.user import User
from app.models.profiles import Driver, Mechanic, Workshop
from app.models.vehicle import Vehicle
from app.models.service_request import ServiceRequest, ServiceOffer
from app.models.services import Specialty, ServiceCategory
from app.models.satelites import Payment, Rating, WorkshopAlert
from app.core.config import get_settings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
settings = get_settings()

def run_migrations_offline() -> None:
    url = settings.database_url_async
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()

# CORRECCIÓN: Sacamos esta función afuera para que sea global
def process_revision_directives(context, revision, directives):
    if config.cmd_opts.autogenerate:
        script = directives[0]
        if getattr(script.upgrade_ops, "is_empty", lambda: False)():
            directives[:] = []

def do_run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        process_revision_directives=process_revision_directives,
    )
    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online() -> None:
    connectable: AsyncEngine = create_async_engine(
        settings.database_url_async,
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

if context.is_offline_mode():
    run_migrations_offline()
else:
    import asyncio
    asyncio.run(run_migrations_online())