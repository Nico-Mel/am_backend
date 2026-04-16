from sqlalchemy import Column, String, Float, Text, DateTime, ForeignKey, Uuid
from sqlalchemy import Integer
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class ServiceRequest(BaseModel):
    """
    Corazón del negocio: Solicitud de auxilio vehicular.
    Conecta al conductor, su vehículo y (posteriormente) al mecánico.
    """
    __tablename__ = "service_requests"

    # --- Llaves Foráneas ---
    # Obligatorios al momento de pedir auxilio
    driver_id = Column(Uuid, ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False)
    vehicle_id = Column(Uuid, ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False)
    
    # Se llenan después (pueden ser nulos al principio)
    mechanic_id = Column(Uuid, ForeignKey("mechanics.id", ondelete="SET NULL"), nullable=True)
    category_id = Column(Uuid, ForeignKey("service_categories.id", ondelete="RESTRICT"), nullable=True) # Lo habilitamos en la Fase 3

    # --- Datos del Incidente ---
    estado = Column(String(50), default="pendiente", nullable=False, index=True) # Ej: pendiente, asignado, en_curso, completado, cancelado
    descripcion_text = Column(Text, nullable=False)
    secundary_problem = Column(Text, nullable=True)
    
    # --- Ubicación y Multimedia ---
    latitud = Column(Float, nullable=False)
    longitud = Column(Float, nullable=False)
    foto_url = Column(String(255), nullable=True)

    # --- Análisis de IA ---
    ia_tipo_danio = Column(String(100), nullable=True)
    ia_parte_afectada = Column(String(100), nullable=True)
    ia_confianza = Column(Float, nullable=True)

    # --- Costos y Tiempos ---
    costo_estimado = Column(Float, nullable=True)
    costo_final = Column(Float, nullable=True)
    acc_date = Column(DateTime, nullable=True)  # Cuando el mecánico acepta
    comp_date = Column(DateTime, nullable=True) # Cuando el servicio termina

    # --- Relaciones ---
    driver = relationship("Driver", back_populates="service_requests")
    vehicle = relationship("Vehicle", back_populates="service_requests") # Descomentar cuando unas el modelo Vehicle
    mechanic = relationship("Mechanic", back_populates="service_requests")
    category = relationship("ServiceCategory", back_populates="service_requests")
    offers = relationship("ServiceOffer", back_populates="request", cascade="all, delete-orphan")
    # satelites:
    payment = relationship("Payment", back_populates="request", uselist=False, cascade="all, delete-orphan")
    rating = relationship("Rating", back_populates="request", uselist=False, cascade="all, delete-orphan")
    alerts = relationship("WorkshopAlert", back_populates="request", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<ServiceRequest id={self.id} estado={self.estado}>"
    
class ServiceOffer(BaseModel):
    """
    Modelo InDrive: La oferta que hace un mecánico a un pedido de auxilio.
    """
    __tablename__ = "service_offers"

    request_id = Column(Uuid, ForeignKey("service_requests.id", ondelete="CASCADE"), nullable=False)
    mechanic_id = Column(Uuid, ForeignKey("mechanics.id", ondelete="CASCADE"), nullable=False)
    
    precio_ofertado = Column(Float, nullable=False)
    tiempo_llegada_minutos = Column(Integer, nullable=True) # Ej: "Llego en 15 minutos"
    estado = Column(String(50), default="pendiente", nullable=False) # pendiente, aceptada, rechazada

    # Relaciones
    request = relationship("ServiceRequest", back_populates="offers")
    mechanic = relationship("Mechanic", back_populates="offers")