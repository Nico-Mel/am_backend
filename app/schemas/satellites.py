from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from uuid import UUID
from datetime import datetime

# --- PAYMENT ---
class PaymentCreate(BaseModel):
    monto: float = Field(..., gt=0)
    metodo_pago: str = Field(..., description="QR o Efectivo")
    comprobante_url: Optional[str] = None

class PaymentResponse(PaymentCreate):
    id: UUID
    request_id: UUID
    estado_pago: str
    confirm_mechanic: bool
    model_config = ConfigDict(from_attributes=True)

# --- RATING ---
class RatingCreate(BaseModel):
    puntuacion: int = Field(..., ge=1, le=5, description="Estrellas del 1 al 5")
    comment: Optional[str] = None

class RatingResponse(RatingCreate):
    id: UUID
    request_id: UUID
    mechanic_id: UUID
    model_config = ConfigDict(from_attributes=True)