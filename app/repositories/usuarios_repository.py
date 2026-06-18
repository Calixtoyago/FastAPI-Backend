from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.models import Usuario

def criar_usuario_repository(db: Session, dados):
    novo_user = Usuario(
        nome = dados.nome,
        email = dados.email,
        cpf = dados.cpf
    )
    db.add(novo_user)
    db.flush()
    return novo_user

def buscar_usuario_por_id_repository(db, id):
    query = select(Usuario).where(Usuario.id == id)
    return db.execute(query).scalar_one_or_none()

def buscar_usuario_por_cpf_repository(db, cpf):
    query = select(Usuario).where(Usuario.cpf == cpf)
    return db.execute(query).scalar_one_or_none()

def buscar_usuario_por_email_repository(db, email):
    query = select(Usuario).where(Usuario.email == email)
    return db.execute(query).scalar_one_or_none()

def buscar_usuario_por_cpf_email_repository(db, cpf, email):
    query = select(Usuario).where(Usuario.cpf == cpf, Usuario.email == email)
    return db.execute(query).scalar_one_or_none() 

def listar_usuarios_repository(db, limit, offset):
    query = select(Usuario).offset(offset).limit(limit)
    return db.execute(query).scalars().all()