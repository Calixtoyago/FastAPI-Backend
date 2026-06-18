from fastapi import APIRouter, Depends
from app.schemas.conta_bancaria_schema import ContaBancariaCreate, ContaBancariaResponse
from app.services.conta_bancaria_service import *
from sqlalchemy.orm import Session
from database import get_db
from pydantic import EmailStr

router = APIRouter(prefix="/contas", tags=["ContaBancaria"])

#POST - criar conta bancaria
@router.post("/", response_model=ContaBancariaResponse)
def criar_conta_bancaria_router(conta: ContaBancariaCreate, db: Session = Depends(get_db)):
    return criar_conta_bancaria_service(db, conta)

#GET - buscar conta por id
@router.get("/id/{id}", response_model=ContaBancariaResponse)
def buscar_conta_por_id_router(id: int, db: Session = Depends(get_db)):
    return buscar_conta_por_id_service(db, id)

#GET - buscar conta por numero
@router.get("/numero_conta/{numero_conta}", response_model=ContaBancariaResponse)
def buscar_conta_por_numero_router(numero_conta: str, db: Session = Depends(get_db)):
    return buscar_conta_por_numero_service(db, numero_conta)

#GET - buscar conta por usuario
@router.get("/usuario", response_model=list[ContaBancariaResponse])
def buscar_contas_por_usuario_router(cpf: str, email: EmailStr, db: Session = Depends(get_db)):
    return buscar_contas_por_usuario_service(db, cpf, email)

#GET - listar todas as contas
@router.get("/", response_model=list[ContaBancariaResponse])
def listar_contas_router(limit: int = 10, offset: int = 0, db: Session = Depends(get_db)):
    return listar_contas_service(db, limit, offset)

#PATCH - encerrar conta
# mudar o status para ENCERRADA
@router.patch("/numero_conta/{numero_conta}/encerrar", response_model=ContaBancariaResponse)
def encerrar_conta_router(cpf: str, email: EmailStr, numero_conta: str, db: Session = Depends(get_db)):
    return encerrar_conta_service(db, cpf, email, numero_conta)