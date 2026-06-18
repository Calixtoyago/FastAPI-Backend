from fastapi import APIRouter, Depends
from app.schemas.cartao_schema import CartaoCreate, CartaoResponse
from app.services.cartao_service import *
from sqlalchemy.orm import Session
from database import get_db
from pydantic import EmailStr

router = APIRouter(prefix="/cartoes", tags=["Cartao"])

#POST - criar cartao
@router.post("/", response_model=CartaoResponse)
def criar_cartao_router(cartao: CartaoCreate, db: Session = Depends(get_db)):
    return criar_cartao_service(db, cartao)

#GET - buscar por id
@router.get("/id/{id}", response_model=CartaoResponse)
def buscar_cartao_por_id_router(id: int, db: Session = Depends(get_db)):
    return buscar_cartao_por_id_service(db, id)

#GET - buscar por numero do cartao
@router.get("/numero/{numero_cartao}", response_model=CartaoResponse)
def buscar_cartao_por_numero_router(numero_cartao: str, db: Session = Depends(get_db)):
    return buscar_cartao_por_numero_service(db, numero_cartao)

#GET - buscar por conta
@router.get("/conta/{numero_conta}", response_model=list[CartaoResponse])
def buscar_cartao_por_conta_router(numero_conta: str, db: Session = Depends(get_db)):
    return buscar_cartao_por_conta_service(db, numero_conta)

#GET - buscar por usuario
@router.get("/usuario", response_model=list[CartaoResponse])
def buscar_cartao_por_usuario_router(cpf: str, email: EmailStr, db: Session = Depends(get_db)):
    return buscar_cartao_por_usuario_service(db, cpf, email)

#GET - listar cartoes
@router.get("/", response_model=list[CartaoResponse])
def listar_cartoes_router(limit: int = 10, offset: int = 0, db: Session = Depends(get_db)):
    return listar_cartoes_service(db, limit, offset)

#PATCH - bloquear cartao
@router.patch("/{numero_cartao}/bloquear", response_model=CartaoResponse)
def bloquear_cartao_router(numero_cartao: str, numero_conta: str, cpf: str, email: EmailStr, db: Session = Depends(get_db)):
    return bloquear_cartao_service(db, numero_cartao, numero_conta, cpf, email)

#PATCH - desbloquear cartao
@router.patch("/{numero_cartao}/desbloquear", response_model=CartaoResponse)
def desbloquear_cartao_router(numero_cartao: str, numero_conta: str, cpf: str, email: EmailStr, db: Session = Depends(get_db)):
    return desbloquear_cartao_service(db, numero_cartao, numero_conta, cpf, email)

#PATCH - cancelar cartao
@router.patch("/{numero_cartao}/cancelar", response_model=CartaoResponse)
def cancelar_cartao_router(numero_cartao: str, numero_conta: str, cpf: str, email: EmailStr, db: Session = Depends(get_db)):
    return cancelar_cartao_service(db, numero_cartao, numero_conta, cpf, email)