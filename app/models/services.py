from sqlalchemy import Column, String, Boolean, Float, Text, ForeignKey, Table, Uuid
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

# --- Tablas Pivote (Many-to-Many) ---
# no necesitan id, created_at, updated_at
mechanic_skills = Table(
    "mechanic_skills",
    BaseModel.registry.metadata,
    Column("mechanic_id", Uuid, ForeignKey("mechanics.id", ondelete="CASCADE"), primary_key=True),
    Column("specialty_id", Uuid, ForeignKey("especialties.id", ondelete="CASCADE"), primary_key=True),
)

workshop_services = Table(
    "workshop_services",
    BaseModel.registry.metadata,
    Column("workshop_id", Uuid, ForeignKey("workshops.id", ondelete="CASCADE"), primary_key=True),
    Column("specialty_id", Uuid, ForeignKey("especialties.id", ondelete="CASCADE"), primary_key=True),
)

class ServiceCategory(BaseModel):
    """
    Categoría general del problema (Ej: Electricidad, Mecánica General, Grúa)
    """
    __tablename__ = "service_categories"

    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    costo_estm_min = Column(Float, nullable=True)
    costo_estm_max = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    specialty_id = Column(Uuid, ForeignKey("especialties.id"), nullable=True)

    # Relaciones
    service_requests = relationship("ServiceRequest", back_populates="category")
    specialty = relationship("Specialty", back_populates="service_categories")

    def __repr__(self) -> str:
        return f"<ServiceCategory {self.nombre}>"


class Specialty(BaseModel):
    """
    Especialidad técnica específica (Ej: Baterías, Llantas, Frenos)
    """
    __tablename__ = "especialties"

    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)

    # Relaciones Many-to-Many
    mechanics = relationship("Mechanic", secondary=mechanic_skills, back_populates="specialties")
    workshops = relationship("Workshop", secondary=workshop_services, back_populates="specialties")

    # Relación One-to-Many con ServiceCategory
    service_categories = relationship("ServiceCategory", back_populates="specialty")
    def __repr__(self) -> str:
        return f"<Specialty {self.nombre}>"