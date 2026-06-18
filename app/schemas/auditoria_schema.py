from pydantic import BaseModel, ConfigDict
from datetime import datetime
from app.models.models import AuditoriaTabela, AuditoriaAcao

class AuditoriaResponse(BaseModel):
    id: int
    tabela: AuditoriaTabela
    registro_id: int
    acao: AuditoriaAcao
    campo_alterado: str | None
    valor_antes: str | None
    valor_depois: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
