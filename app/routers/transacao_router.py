from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from pydantic import EmailStr
from app.schemas.transacao_schema import *
from app.services.transacao_service import *

router = APIRouter(prefix="/transacoes", tags=["Transacao"])

# POST - depósito
@router.post("/deposito", response_model=TransacaoResponse)
def criar_deposito_router(deposito: DepositoCreate, db: Session = Depends(get_db)):
    return criar_deposito_transacao_service(db, deposito)

# POST - saque
@router.post("/saque", response_model=TransacaoResponse)
def criar_saque_router(saque: SaqueCreate, db: Session = Depends(get_db)):
    return criar_saque_transacao_service(db, saque)

# POST - transferência
@router.post("/transferencia", response_model=TransacaoResponse)
def criar_transferencia_router(transferencia: TransferenciaCreate, db: Session = Depends(get_db)):
    return criar_transferencia_transacao_service(db, transferencia)

# POST - compra no cartão
@router.post("/compra", response_model=TransacaoResponse)
def criar_compra_router(compra: CompraCartaoCreate, db: Session = Depends(get_db)):
    return criar_compra_cartao_transacao_service(db, compra)

# POST - pagamento do cartão
@router.post("/pagamento-cartao", response_model=TransacaoResponse)
def criar_pagamento_router(pagamento: PagamentoCartaoCreate, db: Session = Depends(get_db)):
    return criar_pagamento_transacao_service(db, pagamento)

# POST - estorno
@router.post("/estorno", response_model=TransacaoResponse)
def criar_estorno_router(estorno: EstornoCreate, db: Session = Depends(get_db)):
    return criar_estorno_transacao_service(db, estorno)

# GET - buscar por id
@router.get("/id/{id}", response_model=TransacaoResponse)
def buscar_transacao_por_id_router(id: int, db: Session = Depends(get_db)):
    return buscar_transacao_por_id_service(db, id)

# GET - transações de um usuário (por cpf + email)
@router.get("/usuario", response_model=list[TransacaoResponse])
def buscar_transacoes_por_usuario_router(cpf: str, email: EmailStr, db: Session = Depends(get_db)):
    return buscar_transacoes_por_usuario_service(db, cpf, email)

# GET - listar com filtros (tipo, status) + paginação
@router.get("/", response_model=list[TransacaoResponse])
def listar_transacoes_router(
    limit: int = 10,
    offset: int = 0,
    tipo: TransacaoTipo | None = None,
    status: TransacaoStatus | None = None,
    db: Session = Depends(get_db),
):
    return listar_transacoes_service(db, limit, offset, tipo, status)