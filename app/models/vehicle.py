"""
Modelo de Vehículos.
Un conductor (Driver) puede tener múltiples vehículos registrados.
"""

from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, Uuid
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Vehicle(BaseModel):
    """Vehículos registrados por los conductores."""
    __tablename__ = "vehicles"

    # Llave foránea hacia el perfil del conductor (Relación Muchos a 1)
    driver_id = Column(Uuid, ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False, index=True)    
    placa = Column(String(20), nullable=False, index=True)
    marca = Column(String(50), nullable=False)
    modelo = Column(String(50), nullable=False)
    anio = Column(Integer, nullable=True)
    color = Column(String(30), nullable=True)
    is_principal = Column(Boolean, default=True) # Para saber cuál es su auto por defecto

    # Relaciones
    driver = relationship("Driver", back_populates="vehicles")
    service_requests = relationship("ServiceRequest", back_populates="vehicle")
    # Aquí en el futuro conectaremos los Service Requests:
    # service_requests = relationship("ServiceRequest", back_populates="vehicle")

    def __repr__(self) -> str:
        return f"<Vehicle {self.placa}>"