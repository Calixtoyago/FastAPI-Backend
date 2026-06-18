from sqlalchemy.orm import Session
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
