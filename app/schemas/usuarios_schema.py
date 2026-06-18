from pydantic import BaseModel, EmailStr, ConfigDict, field_validator

class UsuarioCreate(BaseModel):
    nome: str
    email: EmailStr
    cpf: str

    @field_validator("cpf")
    @classmethod
    def cpf_valido(cls, v):
        if len(v) != 11 or not v.isdigit():
            raise ValueError("CPF deve ter 11 dígitos numéricos")
        return v

class UsuarioResponse(UsuarioCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)