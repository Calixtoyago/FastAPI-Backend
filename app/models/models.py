from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Enum, String, Integer, Numeric, ForeignKey, DateTime, func, CheckConstraint
from datetime import datetime
from database import Base
from decimal import Decimal
import enum


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True, nullable=False)
    cpf: Mapped[str] = mapped_column(String(11), unique=True, index=True, nullable=False)

    contas: Mapped[list["ContaBancaria"]] = relationship("ContaBancaria", back_populates="usuario")

class ContaStatus(str, enum.Enum):
    ATIVA = "ativa"
    BLOQUEADA = "bloqueada"
    ENCERRADA = "encerrada"

class ContaBancaria(Base):
    __tablename__ = "conta_bancaria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"))
    saldo: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    numero_conta: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    status: Mapped[ContaStatus] = mapped_column(Enum(ContaStatus), nullable=False, default=ContaStatus.ATIVA)

    #Relacao Usuario 1:N ContaBancaria
    usuario: Mapped["Usuario"] = relationship("Usuario", back_populates="contas")

    #Relacao Conta 1:N ContaBancaria
    cartoes: Mapped[list["Cartao"]] = relationship("Cartao", back_populates="conta_bancaria")

    transacoes_origem: Mapped[list["Transacao"]] = relationship("Transacao",foreign_keys="[Transacao.conta_origem_id]",back_populates="conta_origem")

    transacoes_destino: Mapped[list["Transacao"]] = relationship("Transacao",foreign_keys="[Transacao.conta_destino_id]",back_populates="conta_destino")

class CartaoStatus(str, enum.Enum):
    ATIVO = "ativo"
    BLOQUEADO = "bloqueado"
    LIMITE_ATINGIDO = "limite_atingido"
    CANCELADO = "cancelado"

class Cartao(Base):
    __tablename__ = "cartao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conta_id: Mapped[int] = mapped_column(Integer, ForeignKey("conta_bancaria.id"))
    numero_cartao: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    limite_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("1000.00"), nullable=False)
    limite_usado: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    status: Mapped[CartaoStatus] = mapped_column(Enum(CartaoStatus), nullable=False, default=CartaoStatus.ATIVO)

    conta_bancaria: Mapped["ContaBancaria"] = relationship("ContaBancaria", back_populates="cartoes")

    transacoes: Mapped[list["Transacao"]] = relationship("Transacao", foreign_keys="[Transacao.cartao_id]", back_populates="cartao")

class TransacaoTipo(str, enum.Enum):
    DEPOSITO = "DEPOSITO"
    SAQUE = "SAQUE"
    TRANSFERENCIA = "TRANSFERENCIA"
    COMPRA_CARTAO = "COMPRA_CARTAO"
    PAGAMENTO_CARTAO = "PAGAMENTO_CARTAO"
    ESTORNO = "ESTORNO"

class TransacaoStatus(str, enum.Enum):
    CONCLUIDA = "concluida"
    ESTORNADA = "estornada"

class Transacao(Base):
    __tablename__ = "transacao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[TransacaoTipo] = mapped_column(Enum(TransacaoTipo), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[TransacaoStatus] = mapped_column(Enum(TransacaoStatus), nullable=False, default=TransacaoStatus.CONCLUIDA)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    conta_origem_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("conta_bancaria.id"), nullable=True)
    conta_destino_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("conta_bancaria.id"), nullable=True)
    cartao_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cartao.id"), nullable=True)
    compra_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("transacao.id"), nullable=True)

    conta_origem: Mapped["ContaBancaria"] = relationship("ContaBancaria", foreign_keys=[conta_origem_id], back_populates="transacoes_origem")
    conta_destino: Mapped["ContaBancaria"] = relationship("ContaBancaria", foreign_keys=[conta_destino_id], back_populates="transacoes_destino")
    cartao: Mapped["Cartao"] = relationship("Cartao", foreign_keys=[cartao_id], back_populates="transacoes")
    
    __mapper_args__ = {
        "polymorphic_on": "tipo",
    }

    __table_args__ = (
        #Se for saque, conta_origem TEM que existir
        CheckConstraint(
            "(tipo = 'SAQUE' AND conta_origem_id IS NOT NULL) OR (tipo != 'SAQUE')",
            name="chk_saque_tem_origem"
        ),
        # Se for deposito, conta_destino TEM que existir
        CheckConstraint(
            "(tipo = 'DEPOSITO' AND conta_destino_id IS NOT NULL) OR (tipo != 'DEPOSITO')",
            name="chk_deposito_tem_destino"
        ),
        # Se for transferencia, conta_origem e conta_destino TEM que existir
        CheckConstraint(
            "(tipo = 'TRANSFERENCIA' AND conta_origem_id IS NOT NULL AND conta_destino_id IS NOT NULL) OR (tipo != 'TRANSFERENCIA')",
            name="chk_transferencia_contas_id"
        ),
        # Se for compra cartao, cartao TEM que existir
        CheckConstraint(
            "(tipo = 'COMPRA_CARTAO' AND cartao_id IS NOT NULL) OR (tipo != 'COMPRA_CARTAO')",
            name="chk_cartao_tem_cartao_id"
        ),
        # Se for pagamento cartao, conta_origem e cartao_id TEM que existir
        CheckConstraint(
            "(tipo = 'PAGAMENTO_CARTAO' AND conta_origem_id IS NOT NULL AND cartao_id IS NOT NULL) OR (tipo != 'PAGAMENTO_CARTAO')",
            name="chk_pagamento_cartao"
        ),
        # Se for estorno, compra_id TEM que existir
        CheckConstraint(
            "(tipo = 'ESTORNO' AND compra_id IS NOT NULL) OR (tipo != 'ESTORNO')",
            name="chk_estorno_tem_compra_id"
        ),
        # Valor sempre positivo (sua RN-017 já garantida no banco!)
        CheckConstraint("valor > 0", name="chk_valor_positivo"),
    )

class TransacaoSaque(Transacao):
    __mapper_args__ = {
        "polymorphic_identity": TransacaoTipo.SAQUE,
    }

class TransacaoDeposito(Transacao):
    __mapper_args__ = {
        "polymorphic_identity": TransacaoTipo.DEPOSITO,
    }
class TransacaoTransferencia(Transacao):
    __mapper_args__ = {
        "polymorphic_identity": TransacaoTipo.TRANSFERENCIA,
    }

class TransacaoCompraCartao(Transacao):
    __mapper_args__ = {
        "polymorphic_identity": TransacaoTipo.COMPRA_CARTAO,
    }

class TransacaoPagamentoCartao(Transacao):
    __mapper_args__ = {
        "polymorphic_identity": TransacaoTipo.PAGAMENTO_CARTAO,
    }

class TransacaoEstorno(Transacao):
    __mapper_args__ = {
        "polymorphic_identity": TransacaoTipo.ESTORNO,
    }
    compra_original: Mapped["TransacaoCompraCartao"] = relationship(
        "TransacaoCompraCartao",
        foreign_keys="[Transacao.compra_id]",
        remote_side="Transacao.id"
    )

class AuditoriaTabela(str, enum.Enum):
    CARTAO = "cartao"
    CONTA_BANCARIA = "conta_bancaria"
    TRANSACAO = "transacao"
    USUARIO = "usuario"

class AuditoriaAcao(str, enum.Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"

class Auditoria(Base):
    __tablename__ = "auditoria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tabela: Mapped[AuditoriaTabela] = mapped_column(Enum(AuditoriaTabela), nullable=False)
    registro_id: Mapped[int] = mapped_column(Integer, nullable=False)
    acao: Mapped[AuditoriaAcao] = mapped_column(Enum(AuditoriaAcao), nullable=False)
    campo_alterado: Mapped[str | None] = mapped_column(String)
    valor_antes: Mapped[str | None] = mapped_column(String)
    valor_depois: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())