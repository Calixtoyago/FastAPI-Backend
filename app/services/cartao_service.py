from app.repositories.conta_bancaria_repository import buscar_conta_por_numero_repository, buscar_contas_por_usuario_repository
from app.repositories.usuarios_repository import buscar_usuario_por_cpf_email_repository
from app.repositories.cartao_repository import *
from app.models.models import CartaoStatus, ContaStatus
from app.schemas.cartao_schema import CartaoCreate
from app.services.auditoria_service import *
from app.models.models import AuditoriaTabela
from app.core.exceptions import BusinessError, NotFoundError
from sqlalchemy.orm import Session
from decimal import Decimal
from pydantic import EmailStr

def verificar_cartao_do_usuario(db: Session, numero_cartao: str, numero_conta: str, cpf: str, email: EmailStr) -> "Cartao":
    usuario = buscar_usuario_por_cpf_email_repository(db, cpf, email)
    if not usuario:
        raise NotFoundError(
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            details={"cpf": cpf, "email": email}
        )

    conta = buscar_conta_por_numero_repository(db, numero_conta)
    if not conta:
        raise NotFoundError(
            code="ACCOUNT_NOT_FOUND",
            message="Conta bancária não encontrada",
            details={"numero_conta": numero_conta}
        )
    if conta.usuario_id != usuario.id:
        raise BusinessError(
            code="ACCOUNT_NOT_OWNED",
            message="Conta bancária não pertence ao usuário",
            details={"numero_conta": numero_conta, "cpf": cpf}
        )

    cartao = buscar_cartao_por_numero_repository(db, numero_cartao)
    if not cartao:
        raise NotFoundError(
            code="CARD_NOT_FOUND",
            message="Cartão não encontrado",
            details={"numero_cartao": numero_cartao}
        )
    if cartao.conta_id != conta.id:
        raise BusinessError(
            code="CARD_NOT_OWNED",
            message="Cartão não pertence a essa conta bancária",
            details={"numero_cartao": numero_cartao, "numero_conta": numero_conta}
        )

    return cartao

def criar_cartao_service(db: Session, cartao: CartaoCreate):
    conta = buscar_conta_por_numero_repository(db, cartao.numero_conta)
    if not conta:
        raise NotFoundError(
            code="ACCOUNT_NOT_FOUND",
            message="Conta bancária não encontrada",
            details={"numero_conta": cartao.numero_conta}
        )
    if conta.status != ContaStatus.ATIVA:
        raise BusinessError(
            code="INACTIVE_ACCOUNT",
            message="Conta bancária não está ativa",
            details={"numero_conta": conta.numero_conta, "conta_status": conta.status}
        )
    novo_cartao = criar_cartao_repository(db, conta.id, cartao.limite_total)
    registrar_criacao_service(db, AuditoriaTabela.CARTAO, novo_cartao.id)
    db.commit()
    db.refresh(novo_cartao)
    return novo_cartao

def buscar_cartao_por_id_service(db: Session, id: int):
    cartao = buscar_cartao_por_id_repository(db, id)
    if not cartao:
        raise NotFoundError(
            code="CARD_NOT_FOUND",
            message="Cartão não encontrado",
            details={"cartao_id": id}
        )
    return cartao

def buscar_cartao_por_numero_service(db: Session, numero_cartao: str):
    cartao = buscar_cartao_por_numero_repository(db, numero_cartao)
    if not cartao:
        raise NotFoundError(
            code="CARD_NOT_FOUND",
            message="Cartão não encontrado",
            details={"numero_cartao": numero_cartao}
        )
    return cartao

def buscar_cartao_por_conta_service(db: Session, numero_conta: str):
    conta = buscar_conta_por_numero_repository(db, numero_conta)
    if not conta:
        raise NotFoundError(
            code="ACCOUNT_NOT_FOUND",
            message="Conta bancária não encontrada",
            details={"numero_conta": numero_conta}
        )
    return buscar_cartao_por_conta_repository(db, conta.id)   # lista (pode vir [])

def buscar_cartao_por_usuario_service(db: Session, cpf: str, email: EmailStr):
    usuario = buscar_usuario_por_cpf_email_repository(db, cpf, email)
    if not usuario:
        raise NotFoundError(
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            details={"cpf": cpf, "email": email}
        )

    contas = buscar_contas_por_usuario_repository(db, usuario.id)
    cartoes = []
    for conta in contas:
        cartoes.extend(buscar_cartao_por_conta_repository(db, conta.id))
    return cartoes

def listar_cartoes_service(db: Session, limit: int, offset: int):
    return listar_cartoes_repository(db, limit, offset)

def bloquear_cartao_service(db: Session, numero_cartao: str, numero_conta: str, cpf: str, email: EmailStr):
    cartao = verificar_cartao_do_usuario(db, numero_cartao, numero_conta, cpf, email)

    if cartao.status == CartaoStatus.CANCELADO:         
        raise BusinessError(
            code="CARD_PERMANENTLY_CANCELLED",
            message="Cartão cancelado não pode ser alterado",
            details={"numero_cartao": numero_cartao, "cartao_status": cartao.status}
        )
    if cartao.status != CartaoStatus.ATIVO:
        raise BusinessError(
            code="CARD_NOT_ACTIVE",
            message="Cartão não está ativo",
            details={"numero_cartao": numero_cartao, "cartao_status": cartao.status}
        )
    
    registrar_mudanca_status_service(db, AuditoriaTabela.CARTAO, cartao.id, cartao.status, CartaoStatus.BLOQUEADO)
    atualizar_cartao_status_repository(db, cartao, CartaoStatus.BLOQUEADO)
    db.commit()
    db.refresh(cartao)
    return cartao

def desbloquear_cartao_service(db: Session, numero_cartao: str, numero_conta: str, cpf: str, email: EmailStr):
    cartao = verificar_cartao_do_usuario(db, numero_cartao, numero_conta, cpf, email)

    if cartao.status == CartaoStatus.CANCELADO:       
        raise BusinessError(
            code="CARD_PERMANENTLY_CANCELLED",
            message="Cartão cancelado não pode ser alterado",
            details={"numero_cartao": numero_cartao, "cartao_status": cartao.status}
        )
    if cartao.status != CartaoStatus.BLOQUEADO:
        raise BusinessError(
            code="CARD_NOT_BLOCKED",
            message="Cartão não está bloqueado para ser desbloqueado",
            details={"numero_cartao": numero_cartao, "cartao_status": cartao.status}
        )
    
    
    registrar_mudanca_status_service(db, AuditoriaTabela.CARTAO, cartao.id, cartao.status, CartaoStatus.ATIVO)
    atualizar_cartao_status_repository(db, cartao, CartaoStatus.ATIVO)
    db.commit()
    db.refresh(cartao)
    return cartao

def cancelar_cartao_service(db: Session, numero_cartao: str, numero_conta: str, cpf: str, email: EmailStr):
    cartao = verificar_cartao_do_usuario(db, numero_cartao, numero_conta, cpf, email)

    if cartao.status == CartaoStatus.CANCELADO:     
        raise BusinessError(
            code="CARD_PERMANENTLY_CANCELLED",
            message="Cartão já está cancelado",
            details={"numero_cartao": numero_cartao, "cartao_status": cartao.status}
        )
    if cartao.limite_usado > Decimal("0.00"):
        raise BusinessError(
            code="CARD_HAS_OUTSTANDING_LIMIT",
            message="Cartão com limite em aberto não pode ser cancelado",
            details={"numero_cartao": cartao.numero_cartao, "limite_usado": str(cartao.limite_usado), "limite_total": str(cartao.limite_total)}
        )
    
    registrar_mudanca_status_service(db, AuditoriaTabela.CARTAO, cartao.id, cartao.status, CartaoStatus.CANCELADO)
    atualizar_cartao_status_repository(db, cartao, CartaoStatus.CANCELADO)
    db.commit()
    db.refresh(cartao)
    return cartao
