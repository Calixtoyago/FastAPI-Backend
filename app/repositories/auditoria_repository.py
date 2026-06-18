from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.models import Auditoria, AuditoriaTabela, AuditoriaAcao

def criar_auditoria_repository(db: Session, tabela: AuditoriaTabela, registro_id: int, acao: AuditoriaAcao, 
                               campo_alterado: str | None = None, valor_antes: str | None = None, valor_depois: str | None = None):
    registro = Auditoria(
        tabela=tabela,
        registro_id=registro_id,
        acao=acao,
        campo_alterado=campo_alterado,
        valor_antes=valor_antes,
        valor_depois=valor_depois,
    )
    db.add(registro)         
    return registro

def listar_auditoria_repository(db: Session, limit: int, offset: int,
                                tabela: AuditoriaTabela | None = None,
                                acao: AuditoriaAcao | None = None):
    query = select(Auditoria)

    if tabela is not None:
        query = query.where(Auditoria.tabela == tabela)
    if acao is not None:
        query = query.where(Auditoria.acao == acao)

    query = query.offset(offset).limit(limit)
    return db.execute(query).scalars().all()
