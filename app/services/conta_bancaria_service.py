from app.repositories.conta_bancaria_repository import *
from app.repositories.usuarios_repository import buscar_usuario_por_cpf_email_repository
from app.repositories.cartao_repository import buscar_cartao_por_conta_repository, atualizar_cartao_status_repository
from app.models.models import CartaoStatus, AuditoriaTabela, ContaStatus
from app.schemas.conta_bancaria_schema import ContaBancariaCreate
from app.services.auditoria_service import registrar_criacao_service, registrar_mudanca_status_service
from app.core.exceptions import BusinessError, NotFoundError
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from decimal import Decimal
from pydantic import EmailStr

def criar_conta_bancaria_service(db: Session, contaBancaria: ContaBancariaCreate):
    usuario = buscar_usuario_por_cpf_email_repository(db, contaBancaria.cpf, contaBancaria.email)
    if not usuario:
        raise NotFoundError(
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            details={"cpf": contaBancaria.cpf, "email": contaBancaria.email}
        )
    try:
        nova_conta = criar_conta_bancaria_repository(db, usuario.id)
        registrar_criacao_service(db, AuditoriaTabela.CONTA_BANCARIA, nova_conta.id)
        db.commit()
        db.refresh(nova_conta)
        return nova_conta
    except SQLAlchemyError:
        db.rollback()
        raise BusinessError(
            code="ACCOUNT_CREATION_FAILED",
            message="Não foi possível criar a conta bancária.",
            status_code=500,
        )
    
def buscar_conta_por_id_service(db: Session, id: int):
    conta = buscar_conta_por_id_repository(db, id)
    if not conta:
        raise NotFoundError(
            code="ACCOUNT_NOT_FOUND",
            message="Conta bancária não encontrada",
            details={"conta_id": id}
        )
    return conta

def buscar_conta_por_numero_service(db: Session, numero_conta: str):
    conta = buscar_conta_por_numero_repository(db, numero_conta)
    if not conta:
        raise NotFoundError(
            code="ACCOUNT_NOT_FOUND",
            message="Conta bancária não encontrada",
            details={"numero_conta": numero_conta}
        )
    return conta

def buscar_contas_por_usuario_service(db: Session, cpf: str, email: EmailStr):
    usuario = buscar_usuario_por_cpf_email_repository(db, cpf, email)
    if not usuario:
        raise NotFoundError(
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            details={"cpf": cpf, "email": email}
        )
    return buscar_contas_por_usuario_repository(db, usuario.id)

def listar_contas_service(db: Session, limit: int, offset:int ):
    return listar_contas_repository(db, limit, offset)

def encerrar_conta_service(db: Session, cpf: str, email: EmailStr, numero_conta: str):
    usuario = buscar_usuario_por_cpf_email_repository(db, cpf, email)
    if not usuario:
        raise NotFoundError(
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            details={"cpf": cpf, "email": email}
        )
    
    conta = buscar_conta_por_numero_repository(db, numero_conta)
    if not conta or conta.usuario_id != usuario.id:
        raise NotFoundError(
            code="ACCOUNT_NOT_FOUND",
            message="Conta bancária não encontrada",
            details={"numero_conta": numero_conta}
        )
    if conta.status == ContaStatus.ENCERRADA:        
        raise BusinessError(
            code="ACCOUNT_CLOSED",
            message="Conta bancária está encerrada",
            details={"numero_conta": numero_conta, "conta_status": conta.status}
        )
    if conta.saldo != Decimal("0.00"):               
        raise BusinessError(
            code="ACCOUNT_HAS_BALANCE",
            message="Conta bancária está encerrada",
            details={"numero_conta": numero_conta, "saldo": conta.saldo}
        )
    
    cartoes = buscar_cartao_por_conta_repository(db, conta.id)
    for cartao in cartoes:
        if cartao.status != CartaoStatus.CANCELADO:
            registrar_mudanca_status_service(db, AuditoriaTabela.CARTAO, cartao.id, cartao.status, CartaoStatus.CANCELADO)
            atualizar_cartao_status_repository(db, cartao, CartaoStatus.CANCELADO)
        
    registrar_mudanca_status_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, conta.status, ContaStatus.ENCERRADA)
    atualizar_status_conta_repository(db, conta, ContaStatus.ENCERRADA)
    db.commit()
    db.refresh(conta)
    return conta

def verificar_status_da_conta_service(db: Session, numero_conta: str):
    conta_status = verificar_status_conta_repository(db, numero_conta)
    if not conta_status:
        raise NotFoundError(
            code="ACCOUNT_NOT_FOUND",
            message="Conta bancária não encontrada",
            details={"numero_conta": numero_conta}
        )
    return conta_status