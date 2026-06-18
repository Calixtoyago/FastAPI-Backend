from pydantic import BaseModel, ConfigDict, field_validator
from app.models.models import TransacaoStatus, TransacaoTipo
from decimal import Decimal
from datetime import datetime

class TransacaoBase(BaseModel):
    valor: Decimal

    @field_validator("valor")
    @classmethod
    def valor_positivo(cls, valor):
        if valor <= 0:
            raise ValueError("Valor deve ser maior que zero")
        return valor
    
class SaqueCreate(TransacaoBase):
    numero_conta_origem: str

class DepositoCreate(TransacaoBase):
    numero_conta_destino: str

class TransferenciaCreate(TransacaoBase):
    numero_conta_origem: str
    numero_conta_destino: str

class CompraCartaoCreate(TransacaoBase):
    numero_cartao: str

class PagamentoCartaoCreate(TransacaoBase):
    numero_conta_origem: str
    numero_cartao: str

class EstornoCreate(BaseModel):
    compra_id: int

class TransacaoResponse(BaseModel):
    id: int
    tipo: TransacaoTipo
    valor: Decimal
    status: TransacaoStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)