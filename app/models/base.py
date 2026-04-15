"""
Modelo base que heredan todos los modelos de SQLAlchemy.

Proporciona campos comunes que la mayoría de modelos necesitan:
- id: UUID único para cada registro (bueno para seguridad y replicación)
- created_at: timestamp de creación (zona UTC)
- updated_at: timestamp de última actualización (zona UTC)

¿Por qué UUID en lugar de INTEGER autoincrement?
- Mayor seguridad: no revelan cuántos registros hay (ej: user_id=1 no existe en URLs)
- Mejor para sharding en bases de datos distribuidas (AWS)
- Menos problemas de colisiones en replicación
- Downside: usa más espacio en disco (16 bytes vs 8 bytes)

Uso de gen_random_uuid():
- Función nativa de PostgreSQL que genera UUIDs criptográficamente seguros
- Mejor que generar en Python porque es atómico a nivel de BD
"""

from sqlalchemy import Column, DateTime, Uuid, func
from sqlalchemy.orm import declarative_base
from datetime import datetime, timezone

from app.core.database import Base


class BaseModel(Base):
    """
    Clase base abstracta (no crea tabla) que todos los modelos heredan.
    
    Atributos:
    - id: UUID único, generado por PostgreSQL usando gen_random_uuid()
    - created_at: Timestamp UTC de creación, auto-seteado al insertar
    - updated_at: Timestamp UTC de última actualización, auto-seteado al insertar/actualizar
    
    Uso:
        from app.models.base import BaseModel
        
        class User(BaseModel):
            __tablename__ = "users"
            
            email: str = Column(String(255), unique=True, nullable=False)
            # BaseModel ya proporciona: id, created_at, updated_at
    """
    
    __abstract__ = True  # No crea tabla, solo hereda los campos
    
    # ID como UUID generado por PostgreSQL
    # gen_random_uuid() es más seguro que generar en la aplicación
    id = Column(
        Uuid,
        primary_key=True,
        server_default=func.gen_random_uuid(),
        nullable=False,
    )
    
    # Timestamp de creación (zona UTC)
    # func.now() retorna NOW() en PostgreSQL, timezone-aware
    # Se setea automáticamente al insertar, NO se modifica después
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    
    # Timestamp de última actualización
    # Se setea al insertar y se actualiza cada vez que se modifica el registro
    # onupdate actualiza automáticamente al hacer UPDATE en la BD
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    def __repr__(self) -> str:
        """Representación de debug del modelo."""
        return f"<{self.__class__.__name__} id={self.id}>"
