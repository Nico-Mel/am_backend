"""
Modelos de Perfiles (Herencia 1 a 1 con User).
Separan los datos de autenticación de los datos específicos del negocio.
"""

from sqlalchemy import Column, String, ForeignKey, Float, Integer, Time, Boolean, Uuid
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Driver(BaseModel):
    """Perfil del conductor que pide auxilio."""
    __tablename__ = "drivers"
    
    # Llave foránea a users, unique=True garantiza la relación 1 a 1
    user_id = Column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    ci = Column(String(20), nullable=True)
    nit = Column(String(20), nullable=True)

    # Relaciones
    user = relationship("User", back_populates="driver_profile")
    vehicles = relationship("Vehicle", back_populates="driver", cascade="all, delete-orphan")
    service_requests = relationship("ServiceRequest", back_populates="driver")
    ratings = relationship("Rating", back_populates="driver", cascade="all, delete-orphan")
    def __repr__(self) -> str:
        return f"<Driver user_id={self.user_id}>"


class Mechanic(BaseModel):
    """Perfil del mecánico que atiende los auxilios."""
    __tablename__ = "mechanics"
    
    user_id = Column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    ci = Column(String(20), nullable=False)
    avg_rating = Column(Float, default=0.0)
    comp_works = Column(Integer, default=0) # Trabajos completados
    is_disponible = Column(Boolean, default=False) # Para saber si el mecánico está "En línea" para recibir pedidos
    workshop_id = Column(Uuid, ForeignKey("workshops.id", ondelete="SET NULL"), nullable=True)

    user = relationship("User", back_populates="mechanic_profile")
    workshop = relationship("Workshop", back_populates="mechanics") 
    service_requests = relationship("ServiceRequest", back_populates="mechanic")
    specialties = relationship("Specialty", secondary="mechanic_skills", back_populates="mechanics")
    offers = relationship("ServiceOffer", back_populates="mechanic", cascade="all, delete-orphan")
    ratings = relationship("Rating", back_populates="mechanic", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Mechanic user_id={self.user_id}>"


class Workshop(BaseModel):
    """Perfil del Taller Mecánico."""
    __tablename__ = "workshops"
    
    user_id = Column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    nombre_taller = Column(String(100), nullable=False)
    direccion = Column(String(255), nullable=True)
    latitud = Column(Float, nullable=True)
    longitud = Column(Float, nullable=True)
    hora_apertura = Column(Time, nullable=True)
    hora_cierre = Column(Time, nullable=True)
    qr_pago_url = Column(String(255), nullable=True)
    avg_rating = Column(Float, default=0.0)

    # Relaciones
    user = relationship("User", back_populates="workshop_profile")
    mechanics = relationship("Mechanic", back_populates="workshop")
    specialties = relationship("Specialty", secondary="workshop_services", back_populates="workshops")
    alerts = relationship("WorkshopAlert", back_populates="workshop", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Workshop {self.nombre_taller}>"