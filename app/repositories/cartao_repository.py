from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.models import Cartao, CartaoStatus
from decimal import Decimal
from random import randint
# from fastapi import HTTPException

def gerar_numero_cartao(db: Session):
    while True:
        numero = str(randint(1000000000000000, 9999999999999999))
        if not buscar_cartao_por_numero_repository(db, numero):
            return numero

def criar_cartao_repository(db: Session, conta_id: int, limite_total: Decimal):
    novo_cartao = Cartao(
        conta_id = conta_id,
        numero_cartao = gerar_numero_cartao(db),
        limite_total = limite_total
        # limite_usado - default 0,00
        # status - default ATIVO
    )
    db.add(novo_cartao)
    db.flush()
    return novo_cartao

def buscar_cartao_por_id_repository(db: Session, id: int):
    query = select(Cartao).where(Cartao.id == id)
    return db.execute(query).scalar_one_or_none()

def buscar_cartao_por_numero_repository(db: Session, numero: str):
    query = select(Cartao).where(Cartao.numero_cartao == numero)
    return db.execute(query).scalar_one_or_none()

def buscar_cartao_por_conta_repository(db: Session, conta_id):
    query = select(Cartao).where(Cartao.conta_id == conta_id)
    return db.execute(query).scalars().all()

def listar_cartoes_repository(db: Session, limit: int, offset: int):
    query = select(Cartao).offset(offset).limit(limit)
    return db.execute(query).scalars().all()

def atualizar_cartao_status_repository(db: Session, cartao: Cartao, status: CartaoStatus):
    cartao.status = status
    return cartao

def atualizar_limite_usado_cartao_repository(db: Session, cartao: Cartao, novo_limite: Decimal):
    cartao.limite_usado = novo_limite
    return cartao

# def bloquear_cartao_repository(db: Session, numero_cartao: str):
#     query = select(Cartao).where(Cartao.numero_cartao == numero_cartao)
#     cartao = db.execute(query).scalar_one_or_none()
#     if cartao:
#         cartao.status = CartaoStatus.BLOQUEADO
#         db.commit()
#         db.refresh(cartao)
#     return cartao

# def desbloquear_cartao_repository(db: Session, numero_cartao: str):
#     query = select(Cartao).where(Cartao.numero_cartao == numero_cartao)
#     cartao = db.execute(query).scalar_one_or_none()
#     if cartao:
#         cartao.status = CartaoStatus.ATIVO
#         db.commit()
#         db.refresh(cartao)
#     return cartao

# def cancelar_cartao_repository(db: Session, numero_cartao: str):
#     query = select(Cartao).where(Cartao.numero_cartao == numero_cartao)
#     cartao = db.execute(query).scalar_one_or_none()
#     if cartao:
#         cartao.status = CartaoStatus.CANCELADO
#         db.commit()
#         db.refresh(cartao)
#     return cartao

