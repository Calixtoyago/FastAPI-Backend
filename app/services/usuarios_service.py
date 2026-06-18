from sqlalchemy.exc import SQLAlchemyError
from app.repositories.usuarios_repository import *
from app.schemas.usuarios_schema import UsuarioCreate
from app.services.auditoria_service import registrar_criacao_service
from app.models.models import AuditoriaTabela
from app.core.exceptions import BusinessError, NotFoundError, ConflictError
from sqlalchemy.orm import Session


def criar_usuario_service(db: Session, usuario: UsuarioCreate):
    if buscar_usuario_por_cpf_repository(db, usuario.cpf):
        raise ConflictError(
            code="CPF_ALREADY_EXISTS",
            message="CPF já cadastrado",
            details={"cpf": usuario.cpf}
        )
    if buscar_usuario_por_email_repository(db, usuario.email):
        raise ConflictError(
            code="EMAIL_ALREADY_EXISTS",
            message="Email já cadastrado",
            details={"email": str(usuario.email)}
        )
    try:
        novo_usuario = criar_usuario_repository(db, usuario)
        registrar_criacao_service(db, AuditoriaTabela.USUARIO, novo_usuario.id)
        db.commit()
        db.refresh(novo_usuario)
        return novo_usuario
    except SQLAlchemyError:
        db.rollback()
        raise BusinessError(
            code="USER_CREATION_FAILED",
            message="Não foi possível criar o usuário.",
            status_code=500,
        )

def buscar_usuario_por_id_service(db: Session, id: int):
    usuario = buscar_usuario_por_id_repository(db, id)
    if not usuario:
        raise NotFoundError(
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            details={"usuario_id": id}
        )
    return usuario

def buscar_usuario_por_cpf_service(db: Session, cpf: str):
    usuario = buscar_usuario_por_cpf_repository(db, cpf)
    if not usuario:
        raise NotFoundError(
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            details={"cpf": cpf}
        )
    return usuario

def listar_usuarios_service(db: Session, limit: int, offset:int ):
    return listar_usuarios_repository(db, limit, offset)
    
