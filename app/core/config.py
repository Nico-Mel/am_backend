"""
Configuración centralizada de la aplicación usando Pydantic Settings.
Carga todas las variables de entorno y proporciona configuración tipada para toda la app.

Las variables se cargan desde:
1. Variables de entorno del sistema
2. Archivo .env en la raíz del proyecto

En producción, usar variables de entorno de AWS (ECS, EC2 parameter store, Secrets Manager).
"""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Literal


class Settings(BaseSettings):
    """
    Configuración de la aplicación.
    
    Usa Pydantic v2 BaseSettings para validar y cargar variables de entorno.
    Los valores por defecto son sensatos para desarrollo; producción debe setear
    todas las variables de entorno correspondientes.
    """
    
    # === APLICACIÓN ===
    APP_NAME: str = "Asistencia Vehicular API"
    APP_VERSION: str = "1.0.0"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    
    # === BASE DE DATOS ===
    # Format: postgresql+asyncpg://user:password@localhost:5432/dbname
    # asyncpg es el driver async recomendado para PostgreSQL con SQLAlchemy
    DATABASE_URL: str = "postgresql+asyncpg://usuario:contraseña@localhost:5432/asistencia_vehicular"
    DATABASE_ECHO: bool = False  # Loguear SQL queries en desarrollo (muy verbose)
    
    # Pool de conexiones - importante para producción
    DB_POOL_SIZE: int = 20  # Conexiones simultáneas en el pool
    DB_MAX_OVERFLOW: int = 10  # Conexiones extra si todas están ocupadas
    DB_POOL_TIMEOUT: int = 30  # Segundos esperando una conexión disponible
    DB_POOL_RECYCLE: int = 3600  # Reciclar conexiones cada 1 hora (evita timeout de BD)
    
    # === AUTENTICACIÓN JWT ===
    SECRET_KEY: str = "dev-secret-key-change-in-production-with-strong-value"
    ALGORITHM: str = "HS256"  # Algoritmo JWT (HS256 = HMAC SHA-256)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # Token válido 30 min
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7  # Refresh token válido 7 días
    
    # === AWS ===
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET_NAME: str = "asistencia-vehicular-bucket"
    AWS_COGNITO_USER_POOL_ID: str = ""  # Para futuro (opcional, usar JWT propios por ahora)
    
    # === IA Y EXTERNA APIS ===
    GOOGLE_VISION_API_KEY: str = ""  # Para reconocimiento de daños en vehículos
    OPENAI_API_KEY: str = ""  # Para Whisper (transcripción de audio)
    
    # === REDIS (WebSockets y caché en producción) ===
    REDIS_URL: str = "redis://localhost:6379"
    
    # === CORS ===
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8000", "http://localhost:4200"]
    
    # === PAGINACIÓN POR DEFECTO ===
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    class Config:
        """Configuración de Pydantic Settings."""
        env_file = ".env"  # Cargar desde .env si existe
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignorar variables de entorno que no se definen aquí
    
    @property
    def is_production(self) -> bool:
        """Retorna True si estamos en producción."""
        return self.APP_ENV == "production"
    
    @property
    def is_development(self) -> bool:
        """Retorna True si estamos en desarrollo."""
        return self.APP_ENV == "development"
    
    @property
    def database_url_async(self) -> str:
        """
        Retorna la DATABASE_URL garantizando que use el driver async (asyncpg).
        
        En Pydantic v2, se valida en la instancia, así que asumimos que
        ya contiene el prefijo postgresql+asyncpg:// desde .env
        """
        return self.DATABASE_URL


# Cache de la instancia Settings para que no se cargue múltiples veces
# En FastAPI, se usa como dependency injection
@lru_cache()
def get_settings() -> Settings:
    """
    Retorna la instancia global de Settings (singleton).
    
    Uso en FastAPI:
        from app.core.config import get_settings
        
        async def my_endpoint(settings: Settings = Depends(get_settings)):
            pass
    
    O si necesitas la configuración en servicios (no en endpoints):
        from app.core.config import get_settings
        settings = get_settings()
    """
    return Settings()
