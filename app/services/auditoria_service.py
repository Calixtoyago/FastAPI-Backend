from sqlalchemy.orm import Session
from decimal import Decimal
from app.repositories.auditoria_repository import criar_auditoria_repository, listar_auditoria_repository
from app.models.models import AuditoriaTabela, AuditoriaAcao, ContaStatus, CartaoStatus, TransacaoStatus

def registrar_mudanca_status_service(db: Session, tabela: AuditoriaTabela, registro_id: int,
                             status_antes: ContaStatus | CartaoStatus | TransacaoStatus, 
                             status_depois: ContaStatus | CartaoStatus | TransacaoStatus):
    
    criar_auditoria_repository(
        db,
        tabela=tabela,
        registro_id=registro_id,
        acao=AuditoriaAcao.UPDATE,
        campo_alterado="status",
        valor_antes=str(status_antes),
        valor_depois=str(status_depois),
    )

def registrar_criacao_service(db: Session, tabela: AuditoriaTabela, registro_id: int):
    
    criar_auditoria_repository(
        db,
        tabela=tabela,
        registro_id=registro_id,
        acao=AuditoriaAcao.CREATE,
    )

def registrar_mudanca_campo_service(db: Session, tabela: AuditoriaTabela, registro_id: int,
                            campo: str, valor_antes: Decimal, valor_depois: Decimal):
    
    criar_auditoria_repository(
        db,
        tabela=tabela,
        registro_id=registro_id,
        acao=AuditoriaAcao.UPDATE,
        campo_alterado=campo,
        valor_antes=str(valor_antes),
        valor_depois=str(valor_depois),
    )

def listar_auditoria_service(db: Session, limit: int, offset: int, tabela: AuditoriaTabela | None = None, acao: AuditoriaAcao | None = None):
    return listar_auditoria_repository(db, limit, offset, tabela, acao)