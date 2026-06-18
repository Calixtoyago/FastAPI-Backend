from sqlalchemy.orm import Session
from sqlalchemy import select, or_
from app.models.models import (
    Transacao, TransacaoSaque, 
    TransacaoDeposito, TransacaoTransferencia,
    TransacaoCompraCartao, TransacaoPagamentoCartao,
    TransacaoEstorno, TransacaoStatus, TransacaoTipo
)    
from decimal import Decimal
# from random import randint
# from app.repositories

def criar_saque_transacao_repository(db: Session, valor: Decimal, conta_origem_id: int):
    nova_transacao = TransacaoSaque(
        # tipo = TransacaoTipo.SAQUE, - ja adiciona na tabela pelo polymorphic_identity
        valor = valor,
        # status = TransacaoStatus.CONCLUIDA, - definido por default
        conta_origem_id = conta_origem_id
    )
    db.add(nova_transacao)
    db.flush()
    return nova_transacao

def criar_deposito_transacao_repository(db: Session, valor: Decimal, conta_destino_id: int):
    nova_transacao = TransacaoDeposito(
        # tipo = TransacaoTipo.DEPOSITO, - ja adiciona na tabela pelo polymorphic_identity
        valor = valor,
        # status = TransacaoStatus.CONCLUIDA, - definido por default
        conta_destino_id = conta_destino_id
    )
    db.add(nova_transacao)
    db.flush()
    return nova_transacao

def criar_transferencia_transacao_repository(db: Session, valor: Decimal, conta_origem_id: int, conta_destino_id: int):
    nova_transacao = TransacaoTransferencia(
        # tipo = TransacaoTipo.TRANSFERENCIA, - ja adiciona na tabela pelo polymorphic_identity
        valor = valor,
        # status = TransacaoStatus.CONCLUIDA, - definido por default
        conta_origem_id = conta_origem_id,
        conta_destino_id = conta_destino_id
    )
    db.add(nova_transacao)
    db.flush()
    return nova_transacao

def criar_compra_cartao_transacao_repository(db: Session, valor: Decimal, cartao_id: int):
    nova_transacao = TransacaoCompraCartao(
        # tipo = TransacaoTipo.COMPRA_CARTAO, - ja adiciona na tabela pelo polymorphic_identity
        valor = valor,
        # status = TransacaoStatus.CONCLUIDA, - definido por default
        cartao_id = cartao_id
    )
    db.add(nova_transacao)
    db.flush()
    return nova_transacao

def criar_pagamento_transacao_repository(db: Session, valor: Decimal, conta_origem_id: int, cartao_id: int):
    nova_transacao = TransacaoPagamentoCartao(
        # tipo = TransacaoTipo.PAGAMENTO_CARTAO, - ja adiciona na tabela pelo polymorphic_identity
        valor = valor,
        # status = TransacaoStatus.CONCLUIDA, - definido por default
        conta_origem_id = conta_origem_id,
        cartao_id = cartao_id
    )
    db.add(nova_transacao)
    db.flush()
    return nova_transacao

def criar_estorno_transacao_repository(db: Session, valor: Decimal, compra_id: int):
    nova_transacao = TransacaoEstorno(
        # tipo = TransacaoTipo.ESTORNO, - ja adiciona na tabela pelo polymorphic_identity
        valor = valor,
        # status = TransacaoStatus.CONCLUIDA, - definido por default
        compra_id = compra_id
    )
    db.add(nova_transacao)
    db.flush()
    return nova_transacao

def listar_transacoes_repository(db: Session, limit: int, offset: int, tipo: TransacaoTipo | None = None, status: TransacaoStatus | None = None):
    query = select(Transacao)

    if tipo is not None:
        query = query.where(Transacao.tipo == tipo)
    if status is not None:
        query = query.where(Transacao.status == status)

    query = query.offset(offset).limit(limit)
    return db.execute(query).scalars().all()

def buscar_transacao_por_id_repository(db: Session, id: int):
    query = select(Transacao).where(Transacao.id == id)
    return db.execute(query).scalar_one_or_none()

def buscar_transacao_por_usuario_id_repository(db: Session, conta_id: int): #no service ela busca as contas do usuario para buscar as transacoes
    query = select(Transacao).where(or_(Transacao.conta_origem_id == conta_id, Transacao.conta_destino_id == conta_id))
    return db.execute(query).scalars().all()

def buscar_estorno_por_compra_repository(db: Session, compra_id: int):
    query = select(Transacao).where(Transacao.compra_id == compra_id, Transacao.tipo == TransacaoTipo.ESTORNO)
    return db.execute(query).scalar_one_or_none()

def alterar_status_transacao_repository(db: Session, transacao: Transacao, transacao_status: TransacaoStatus):
    transacao.status = transacao_status
    return transacao