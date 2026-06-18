from pydantic import BaseModel, ConfigDict, field_validator
from app.models.models import CartaoStatus
from decimal import Decimal

class CartaoCreate(BaseModel):
    numero_conta: str
    limite_total: Decimal

    @field_validator("limite_total")
    @classmethod
    def limite_positivo(cls, valor):
        if valor <= 0:
            raise ValueError("Limite total deve ser maior que zero")
        return valor

class CartaoResponse(BaseModel):
    id: int
    numero_cartao: str   
    limite_total: Decimal
    limite_usado: Decimal 
    status: CartaoStatus
    conta_id: int     

    model_config = ConfigDict(from_attributes=True)
    