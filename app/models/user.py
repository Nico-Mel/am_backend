"""
Modelos SQLAlchemy para autenticación y autorización RBAC (Role-Based Access Control).

Estructura:
- Role: roles del sistema (driver, manager, mechanic, admin)
- Permission: permisos granulares (crear_orden, editar_perfil, ver_reportes, etc.)
- RolePermission: tabla pivote que asigna permisos a roles (many-to-many)

"""

from sqlalchemy import Column, String, Boolean, ForeignKey, Text, Integer, Table, Uuid
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


# No hereda de BaseModel porque no necesita id, created_at, updated_at propios
role_permissions = Table(
    "role_permissions",
    BaseModel.registry.metadata,
    Column("role_id", Uuid, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", Uuid, ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)


class Role(BaseModel):
    """
    Rol del sistema (ej: driver, manager, mechanic, admin).
    """
    
    __tablename__ = "roles"
    
    nombre = Column(String(50), unique=True, nullable=False, index=True)
    descripcion = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relaciones
    permissions = relationship(
        "Permission",
        secondary=role_permissions,
        back_populates="roles",
        cascade="all",
    )
    users = relationship("User", back_populates="role", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Role {self.nombre}>"


class Permission(BaseModel):
    """
    Permiso granular del sistema (ej: crear_orden, editar_perfil, ver_reportes).
    
    Los permisos se organizan por módulo/acción. Ej:
    - module="ordenes", accion="crear" => puede crear órdenes
    - module="usuarios", accion="editar" => puede editar usuarios
    
    Atributos:
    - module: módulo de negocio (ej: "ordenes", "usuarios", "reportes")
    - accion: acción específica (ej: "create", "update", "delete", "read")
    - roles: relación many-to-many con Role
    """
    
    __tablename__ = "permissions"
    
    module = Column(String(50), nullable=False, index=True)
    accion = Column(String(50), nullable=False)
    
    # Relaciones
    roles = relationship(
        "Role",
        secondary=role_permissions,
        back_populates="permissions",
    )
    
    def __repr__(self) -> str:
        return f"<Permission {self.nombre}>"


class User(BaseModel):
    
    __tablename__ = "users"
    
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    nombre = Column(String(255), nullable=False)
    telefono = Column(String(20), nullable=True)
    role_id = Column(Uuid, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    foto_url = Column(String(255), nullable=True)
    
    # Relaciones
    # role: relación back_populates con Role
    # Permite: user.role para obtener el objeto Role del usuario
    role = relationship("Role", back_populates="users")
    # Relaciones con los perfiles (1 a 1)
    # uselist=False le dice a SQLAlchemy que es un solo objeto, no una lista
    driver_profile = relationship("Driver", back_populates="user", uselist=False, cascade="all, delete-orphan")
    mechanic_profile = relationship("Mechanic", back_populates="user", uselist=False, cascade="all, delete-orphan")
    workshop_profile = relationship("Workshop", back_populates="user", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<User {self.email}>"
