from fastapi import FastAPI
from app.core.exceptions import BusinessError, business_error_handler
from app.routers.usuarios_router import router as usuarios_router
from app.routers.conta_bancaria_router import router as contas_router
from app.routers.cartao_router import router as cartoes_router
from app.routers.transacao_router import router as transacoes_router
from app.routers.auditoria_router import router as auditoria_router

# Inicializa a aplicação
app = FastAPI(
    title="API - Sistema Bancário",
    description="API para gerenciamento de contas, cartões e transações.",
    version="1.0.0"
)

app.add_exception_handler(BusinessError, business_error_handler)

app.include_router(usuarios_router)
app.include_router(contas_router)
app.include_router(cartoes_router)
app.include_router(transacoes_router)
app.include_router(auditoria_router)

# Cria uma rota raiz só para testar se está tudo funcionando
@app.get("/")
def health_check():
    return {
        "status": "online",
        "mensagem": "A API do Sistema Bancário está rodando perfeitamente!"
    }