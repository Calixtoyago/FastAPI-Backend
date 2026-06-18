from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from app.models.models import Auditoria, AuditoriaAcao, AuditoriaTabela
from app.schemas.auditoria_schema import AuditoriaResponse
from app.services.auditoria_service import listar_auditoria_service

router = APIRouter(prefix="/auditoria", tags=["Auditoria"])

#GET - listar auditorias e filtrar
@router.get("/", response_model=list[AuditoriaResponse])
def listar_auditoria_router(limit: int = 10, offset: int = 0,
                            tabela: AuditoriaTabela | None = None,
                            acao: AuditoriaAcao | None = None,
                            db: Session = Depends(get_db)):
    return listar_auditoria_service(db, limit, offset, tabela, acao)
