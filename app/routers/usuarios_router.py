from fastapi import APIRouter, Depends
from app.schemas.usuarios_schema import UsuarioCreate, UsuarioResponse
from app.services.usuarios_service import *
from sqlalchemy.orm import Session
from database import get_db

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])

#POST - criar usuario
@router.post("/", response_model=UsuarioResponse)
def criar_usuario_router(usuario: UsuarioCreate, db: Session = Depends(get_db)):
    return criar_usuario_service(db, usuario)

#GET - buscar usuario por id
@router.get("/id/{id}", response_model=UsuarioResponse)
def buscar_usuario_por_id_router(id: int, db: Session = Depends(get_db)):
    return buscar_usuario_por_id_service(db, id)

#GET - buscar usuario por cpf
@router.get("/cpf/{cpf}", response_model=UsuarioResponse)
def buscar_usuario_por_cpf_router(cpf: str, db: Session = Depends(get_db)):
    return buscar_usuario_por_cpf_service(db, cpf)

#GET - listar usuarios
@router.get("/", response_model=list[UsuarioResponse])
def listar_usuarios_router(limit: int = 10, offset: int = 0, db: Session = Depends(get_db)):
    return listar_usuarios_service(db, limit, offset)