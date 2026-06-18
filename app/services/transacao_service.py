from fastapi import HTTPException
from app.models.models import ContaStatus
from app.schemas.transacao_schema import *
from app.repositories.transacao_repository import *
from app.repositories.usuarios_repository import buscar_usuario_por_cpf_email_repository
from app.repositories.conta_bancaria_repository import (
    buscar_conta_por_numero_repository, atualizar_saldo_conta_repository,
    atualizar_status_conta_repository, buscar_conta_por_id_repository,
    buscar_contas_por_usuario_repository
)
from app.repositories.cartao_repository import (
    atualizar_cartao_status_repository, buscar_cartao_por_numero_repository, 
    atualizar_limite_usado_cartao_repository, buscar_cartao_por_id_repository
)
from app.models.models import CartaoStatus, ContaStatus
from app.services.auditoria_service import *
from app.models.models import AuditoriaTabela
from app.core.exceptions import BusinessError, NotFoundError
from pydantic import EmailStr
from decimal import Decimal
from sqlalchemy.orm import Session

def buscar_conta(db: Session, numero_conta: str):
    conta = buscar_conta_por_numero_repository(db, numero_conta)
    if not conta:
        raise HTTPException(404, "Conta bancária não encontrada")
    return conta

def listar_transacoes_service(db: Session, limit: int, offset: int, tipo: TransacaoTipo | None = None, status: TransacaoStatus | None = None):
    return listar_transacoes_repository(db, limit, offset, tipo, status)

def buscar_transacao_por_id_service(db: Session, id: int):
    transacao = buscar_transacao_por_id_repository(db, id)
    if not transacao:
        raise HTTPException(404, "Transacao não encontrada")
    return transacao

def buscar_transacoes_por_usuario_service(db: Session, cpf: str, email: EmailStr):
    usuario = buscar_usuario_por_cpf_email_repository(db, cpf, email)
    if not usuario:
        raise HTTPException(404, "Usuário não encontrado")

    contas = buscar_contas_por_usuario_repository(db, usuario.id)

    transacoes = {}
    for conta in contas:
        for transacao in buscar_transacao_por_usuario_id_repository(db, conta.id):
            transacoes[transacao.id] = transacao
    return list(transacoes.values())

def criar_saque_transacao_service(db: Session, saque: SaqueCreate):
    conta = buscar_conta(db, saque.numero_conta_origem)
    
    if conta.status == ContaStatus.BLOQUEADA:
        raise HTTPException(422, "Conta bancária bloqueada")
    if conta.status == ContaStatus.ENCERRADA:
        raise HTTPException(422, "Conta bancária encerrada")
    
    novo_saldo = conta.saldo - saque.valor
    if novo_saldo < Decimal("0"):
        registrar_mudanca_status_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, conta.status, ContaStatus.BLOQUEADA)
        atualizar_status_conta_repository(db, conta, ContaStatus.BLOQUEADA)
    
    transacao_saque = criar_saque_transacao_repository(db, saque.valor, conta.id)
    registrar_criacao_service(db, AuditoriaTabela.TRANSACAO, transacao_saque.id)

    registrar_mudanca_campo_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, "saldo", conta.saldo, novo_saldo)
    atualizar_saldo_conta_repository(db, conta, novo_saldo)

    db.commit()
    db.refresh(transacao_saque)
    return transacao_saque

def criar_deposito_transacao_service(db: Session, deposito: DepositoCreate):
    conta = buscar_conta(db, deposito.numero_conta_destino)

    if conta.status == ContaStatus.ENCERRADA:
        raise HTTPException(422, "Conta bancária encerrada")
    
    novo_saldo = conta.saldo + deposito.valor
    if conta.status == ContaStatus.BLOQUEADA and novo_saldo >= 0:
        registrar_mudanca_status_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, conta.status, ContaStatus.ATIVA)
        atualizar_status_conta_repository(db, conta, ContaStatus.ATIVA)

    transacao_deposito = criar_deposito_transacao_repository(db, deposito.valor, conta.id)
    registrar_criacao_service(db, AuditoriaTabela.TRANSACAO, transacao_deposito.id)

    registrar_mudanca_campo_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, "saldo", conta.saldo, novo_saldo)
    atualizar_saldo_conta_repository(db, conta, novo_saldo)

    db.commit()
    db.refresh(transacao_deposito)
    return transacao_deposito

def criar_transferencia_transacao_service(db: Session, transferencia: TransferenciaCreate):
    conta_origem = buscar_conta(db, transferencia.numero_conta_origem)
    conta_destino = buscar_conta(db, transferencia.numero_conta_destino)

    if transferencia.numero_conta_origem == transferencia.numero_conta_destino:
        raise HTTPException(422, "Origem e destino devem ser contas diferentes")

    if conta_origem.status == ContaStatus.ENCERRADA:
        raise HTTPException(422, "Conta bancária de origem encerrada")
    if conta_origem.status == ContaStatus.BLOQUEADA:
        raise HTTPException(422, "Conta origem está bloqueada")
    if conta_destino.status == ContaStatus.ENCERRADA:
        raise HTTPException(422, "Conta bancária do destino encerrada")
    
    novo_saldo_origem = conta_origem.saldo - transferencia.valor
    if novo_saldo_origem < Decimal("0.0"):
        registrar_mudanca_status_service(db, AuditoriaTabela.CONTA_BANCARIA, conta_origem.id, conta_origem.status, ContaStatus.BLOQUEADA)
        atualizar_status_conta_repository(db, conta_origem, ContaStatus.BLOQUEADA)

    novo_saldo_destino = conta_destino.saldo + transferencia.valor
    if conta_destino.status == ContaStatus.BLOQUEADA and novo_saldo_destino >=0:
        registrar_mudanca_status_service(db, AuditoriaTabela.CONTA_BANCARIA, conta_destino.id, conta_destino.status, ContaStatus.ATIVA)
        atualizar_status_conta_repository(db, conta_destino, ContaStatus.ATIVA)

    transacao_transferencia = criar_transferencia_transacao_repository(db, transferencia.valor, conta_origem.id, conta_destino.id)
    registrar_criacao_service(db, AuditoriaTabela.TRANSACAO, transacao_transferencia.id)

    registrar_mudanca_campo_service(db, AuditoriaTabela.CONTA_BANCARIA, conta_origem.id, "saldo", conta_origem.saldo, novo_saldo_origem)
    atualizar_saldo_conta_repository(db, conta_origem, novo_saldo_origem)

    registrar_mudanca_campo_service(db, AuditoriaTabela.CONTA_BANCARIA, conta_destino.id, "saldo", conta_destino.saldo, novo_saldo_destino)
    atualizar_saldo_conta_repository(db, conta_destino, novo_saldo_destino)

    db.commit()
    db.refresh(transacao_transferencia)
    return transacao_transferencia

def criar_compra_cartao_transacao_service(db: Session, compra_cartao: CompraCartaoCreate):
    cartao = buscar_cartao_por_numero_repository(db, compra_cartao.numero_cartao)
    if not cartao:
        raise HTTPException(404, "Cartão não encontrado")
    
    conta = buscar_conta_por_id_repository(db, cartao.conta_id)
    if conta.status == ContaStatus.BLOQUEADA:
        raise HTTPException(422, "Conta do cartão está bloqueada")

    if cartao.status == CartaoStatus.LIMITE_ATINGIDO:
        raise HTTPException(422, "Limite do cartão estourado")
    if cartao.status == CartaoStatus.CANCELADO:
        raise HTTPException(422, "Cartão cancelado")
    if cartao.status == CartaoStatus.BLOQUEADO:
        raise HTTPException(422, "Cartão bloqueado")
    
    if cartao.limite_usado + compra_cartao.valor > cartao.limite_total:
        raise HTTPException(422, "Compra excede o limite do cartão")
    
    novo_limite_usado = cartao.limite_usado + compra_cartao.valor
    if novo_limite_usado == cartao.limite_total:
        registrar_mudanca_status_service(db, AuditoriaTabela.CARTAO, cartao.id, cartao.status, CartaoStatus.LIMITE_ATINGIDO)
        atualizar_cartao_status_repository(db, cartao, CartaoStatus.LIMITE_ATINGIDO)

    transacao_compra = criar_compra_cartao_transacao_repository(db, compra_cartao.valor, cartao.id)
    registrar_criacao_service(db, AuditoriaTabela.TRANSACAO, transacao_compra.id)

    registrar_mudanca_campo_service(db, AuditoriaTabela.CARTAO, cartao.id, "limite_usado", cartao.limite_usado, novo_limite_usado)
    atualizar_limite_usado_cartao_repository(db, cartao, novo_limite_usado)

    db.commit()
    db.refresh(transacao_compra)
    return transacao_compra

def criar_pagamento_transacao_service(db: Session, pagamento_cartao: PagamentoCartaoCreate):
    conta = buscar_conta(db, pagamento_cartao.numero_conta_origem)
    cartao = buscar_cartao_por_numero_repository(db, pagamento_cartao.numero_cartao)
    if not cartao:
        raise HTTPException(404, "Cartão não encontrado")
    
    if conta.id != cartao.conta_id:
        raise HTTPException(422, "Cartão não pertence a essa conta bancária")

    if conta.saldo < pagamento_cartao.valor:
        raise HTTPException(422, "Saldo da conta insuficiente para pagamento")
    if pagamento_cartao.valor != cartao.limite_usado:
        raise HTTPException(422, "Pagamento deve ser pelo valor total usado")
    
    novo_saldo = conta.saldo - pagamento_cartao.valor
    transacao_pagamento = criar_pagamento_transacao_repository(db, pagamento_cartao.valor, conta.id, cartao.id)
    registrar_criacao_service(db, AuditoriaTabela.TRANSACAO, transacao_pagamento.id)


    registrar_mudanca_campo_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, "saldo", conta.saldo, novo_saldo)
    atualizar_saldo_conta_repository(db, conta, novo_saldo)
    if novo_saldo < Decimal("0.0"):
        registrar_mudanca_status_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, conta.status, ContaStatus.BLOQUEADA)
        atualizar_status_conta_repository(db, conta, ContaStatus.BLOQUEADA)

    registrar_mudanca_campo_service(db, AuditoriaTabela.CARTAO, cartao.id, "limite_usado", cartao.limite_usado, Decimal("0.0"))
    atualizar_limite_usado_cartao_repository(db, cartao, Decimal("0.0"))

    if cartao.status == CartaoStatus.LIMITE_ATINGIDO:
        registrar_mudanca_status_service(db, AuditoriaTabela.CARTAO, cartao.id, cartao.status, CartaoStatus.ATIVO)
        atualizar_cartao_status_repository(db, cartao, CartaoStatus.ATIVO)

    db.commit()
    db.refresh(transacao_pagamento)
    return transacao_pagamento

def criar_estorno_transacao_service(db: Session, estorno: EstornoCreate):
    compra = buscar_transacao_por_id_repository(db, estorno.compra_id)
    if not compra or compra.tipo != TransacaoTipo.COMPRA_CARTAO:
        raise HTTPException(404, "Compra não encontrada")

    cartao_compra = buscar_cartao_por_id_repository(db, compra.cartao_id)
    if cartao_compra.status == CartaoStatus.CANCELADO:
        raise HTTPException(422, "Cartão da compra já foi cancelado")

    if compra.status != TransacaoStatus.CONCLUIDA:
        raise HTTPException(422, "Compra já estornada")
    if buscar_estorno_por_compra_repository(db, estorno.compra_id):
        raise HTTPException(422, "Compra já foi estornada")

    transacao_estorno = criar_estorno_transacao_repository(db, compra.valor, compra.id)
    registrar_criacao_service(db, AuditoriaTabela.TRANSACAO, transacao_estorno.id)

    registrar_mudanca_status_service(db, AuditoriaTabela.TRANSACAO, compra.id, compra.status, TransacaoStatus.ESTORNADA)
    alterar_status_transacao_repository(db, compra, TransacaoStatus.ESTORNADA)

    novo_limite = cartao_compra.limite_usado - compra.valor
    if novo_limite >= Decimal("0"):
        registrar_mudanca_campo_service(db, AuditoriaTabela.CARTAO, cartao_compra.id, "limite_usado", cartao_compra.limite_usado, novo_limite)
        atualizar_limite_usado_cartao_repository(db, cartao_compra, novo_limite)
        if cartao_compra.status == CartaoStatus.LIMITE_ATINGIDO and novo_limite < cartao_compra.limite_total:
            registrar_mudanca_status_service(db, AuditoriaTabela.CARTAO, cartao_compra.id, cartao_compra.status, CartaoStatus.ATIVO)
            atualizar_cartao_status_repository(db, cartao_compra, CartaoStatus.ATIVO)
    else:
        conta = buscar_conta_por_id_repository(db, cartao_compra.conta_id)
        novo_saldo = conta.saldo + compra.valor
        registrar_mudanca_campo_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, "saldo", conta.saldo, novo_saldo)
        atualizar_saldo_conta_repository(db, conta, novo_saldo)
        if conta.status == ContaStatus.BLOQUEADA and novo_saldo >= Decimal("0"):
            registrar_mudanca_status_service(db, AuditoriaTabela.CONTA_BANCARIA, conta.id, conta.status, ContaStatus.ATIVA)
            atualizar_status_conta_repository(db, conta, ContaStatus.ATIVA)

    db.commit()
    db.refresh(transacao_estorno)
    return transacao_estorno
