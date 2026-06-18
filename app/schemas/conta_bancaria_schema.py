from pydantic import BaseModel, EmailStr, ConfigDict
from app.models.models import ContaStatus
from decimal import Decimal

class ContaBancariaCreate(BaseModel):
    cpf: str
    email: EmailStr

class ContaBancariaResponse(BaseModel):
    id: int
    usuario_id: int
    numero_conta: str
    saldo: Decimal
    status: ContaStatus

    model_config = ConfigDict(from_attributes=True)