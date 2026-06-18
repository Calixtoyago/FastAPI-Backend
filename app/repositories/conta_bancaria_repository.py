from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.models import ContaBancaria, ContaStatus
from decimal import Decimal
from random import randint


def gerar_numero_conta_unico(db: Session) -> str:
    while True:
        numero = str(randint(1000000, 9999999))
        if not buscar_conta_por_numero_repository(db, numero):
            return numero

def criar_conta_bancaria_repository(db: Session, usuario_id):
    nova_conta = ContaBancaria(
        usuario_id = usuario_id,
        saldo = Decimal("0.00"),
        numero_conta = gerar_numero_conta_unico(db)
        #status já entra como ATIVA por default no models.py
    )
    db.add(nova_conta)
    db.flush()
    return nova_conta

def buscar_conta_por_id_repository(db: Session, id: int):
    query = select(ContaBancaria).where(ContaBancaria.id == id)
    return db.execute(query).scalar_one_or_none()

def buscar_conta_por_numero_repository(db: Session, numero_conta: str):
    query = select(ContaBancaria).where(ContaBancaria.numero_conta == numero_conta)
    return db.execute(query).scalar_one_or_none()

def buscar_contas_por_usuario_repository(db: Session, usuario_id: int):
    # usuario_id = buscar_usuario_por_cpf_email_repository(db, cpf, email)
    query = select(ContaBancaria).where(ContaBancaria.usuario_id == usuario_id)
    return db.execute(query).scalars().all()

def listar_contas_repository(db: Session, limit: int, offset: int):
    query = select(ContaBancaria).offset(offset).limit(limit)
    return db.execute(query).scalars().all()

# def encerrar_conta_repository(db: Session, numero_conta: str):
#     query = select(ContaBancaria).where(ContaBancaria.numero_conta == numero_conta)
#     conta = db.execute(query).scalar_one_or_none()
#     if conta.saldo != Decimal("0.00"):
#         raise HTTPException (422, "A conta possui saldo")
#     if conta:
#         conta.status = ContaStatus.ENCERRADA
#         db.commit()
#         db.refresh(conta)
#     return conta

def atualizar_status_conta_repository(db: Session, conta: ContaBancaria, status: ContaStatus):
    conta.status = status
    return conta

def verificar_status_conta_repository(db: Session, numero_conta: str):
    query = select(ContaBancaria.status).where(ContaBancaria.numero_conta == numero_conta)
    return db.execute(query).scalar_one_or_none()

def atualizar_saldo_conta_repository(db: Session, conta: ContaBancaria, novo_saldo: Decimal):
    conta.saldo = novo_saldo
    return conta
