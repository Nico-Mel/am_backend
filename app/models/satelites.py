from sqlalchemy import Column, String, Float, Integer, Boolean, ForeignKey, Text, DateTime, Uuid
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.models.base import BaseModel

class Payment(BaseModel):
    """Satélite 1: El Pago. Nace cuando el auxilio termina."""
    __tablename__ = "payments"

    # Relación 1 a 1 con el request
    request_id = Column(Uuid, ForeignKey("service_requests.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    monto = Column(Float, nullable=False)
    metodo_pago = Column(String(50), nullable=False) # Ej: QR, Efectivo
    estado_pago = Column(String(50), default="pendiente") # pendiente, pagado
    comprobante_url = Column(String(255), nullable=True)
    
    confirm_mechanic = Column(Boolean, default=False)
    confirmacion_fecha = Column(DateTime, nullable=True)

    # Relación
    request = relationship("ServiceRequest", back_populates="payment")


class Rating(BaseModel):
    """Satélite 2: La Calificación. Nace después del pago."""
    __tablename__ = "ratings"

    request_id = Column(Uuid, ForeignKey("service_requests.id", ondelete="CASCADE"), unique=True, nullable=False)
    driver_id = Column(Uuid, ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False)
    mechanic_id = Column(Uuid, ForeignKey("mechanics.id", ondelete="CASCADE"), nullable=False)

    puntuacion = Column(Integer, nullable=False) # 1 al 5
    comment = Column(Text, nullable=True)

    # Relaciones
    request = relationship("ServiceRequest", back_populates="rating")
    driver = relationship("Driver", back_populates="ratings")
    mechanic = relationship("Mechanic", back_populates="ratings")


class WorkshopAlert(BaseModel):
    """Satélite 3: La Alerta. Notifica a los talleres cercanos."""
    __tablename__ = "workshop_alerts"

    request_id = Column(Uuid, ForeignKey("service_requests.id", ondelete="CASCADE"), nullable=False)
    workshop_id = Column(Uuid, ForeignKey("workshops.id", ondelete="CASCADE"), nullable=False)

    estado_alerta = Column(String(50), default="enviada") # enviada, vista, ignorada
    send_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    answered_at = Column(DateTime, nullable=True)

    # Relaciones
    request = relationship("ServiceRequest", back_populates="alerts")
    workshop = relationship("Workshop", back_populates="alerts")